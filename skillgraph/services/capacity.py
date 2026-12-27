
from dataclasses import dataclass
from datetime import date, timedelta
from math import isfinite

from neo4j.time import Date

WORKDAYS_PER_WEEK = 5
DEFAULT_WEEKLY_CAPACITY = 40.0


@dataclass(frozen=True)
class Schedule:
    start: date
    end: date
    hours: float
    team_size: int

    @classmethod
    def from_values(cls, start, end, hours, team_size):
        start = start.to_native() if isinstance(start, Date) else start
        end = end.to_native() if isinstance(end, Date) else end
        if not isinstance(start, date) or not isinstance(end, date) or end < start:
            return None
        hours = float(hours or 0)
        if not isfinite(hours) or hours < 0:
            return None
        return cls(start, end, hours, max(int(team_size or 1), 1))

    @property
    def workdays(self):
        """Count Monday to Friday. Keep in step with AVAILABILITY in config.py."""
        weeks, rest = divmod((self.end - self.start).days + 1, 7)
        return weeks * WORKDAYS_PER_WEEK + sum(
            (self.start.weekday() + offset) % 7 < WORKDAYS_PER_WEEK for offset in range(rest)
        )

    @property
    def hours_per_person_day(self):
        # A task scheduled only on a weekend uses its calendar days.
        return self.hours / self.team_size / (self.workdays or (self.end - self.start).days + 1)

    def remaining(self, day):
        """The part from `day` on at the same daily load, or None once the schedule has ended."""
        if day <= self.start:
            return self
        if day > self.end:
            return None
        rest = Schedule(day, self.end, 0, self.team_size)
        days = rest.workdays if self.workdays else (self.end - day).days + 1
        return Schedule(day, self.end, self.hours_per_person_day * self.team_size * days, self.team_size)


def next_workday(day):
    return day + timedelta(days=7 - day.weekday() if day.weekday() >= WORKDAYS_PER_WEEK else 0)


def fits_capacity(schedule, existing, weekly_capacity, availability_percent=100.0):
    daily_capacity = weekly_capacity * min(max(availability_percent, 0), 100) / 100 / WORKDAYS_PER_WEEK
    if daily_capacity <= 0:
        return False

    # Weekday tasks and weekend-only tasks never use the same day.
    bookings = [booking for booking in existing if bool(booking.workdays) == bool(schedule.workdays)]
    # Demand can only rise on the first working day of the schedule or of a booking.
    days = {schedule.start, *(booking.start for booking in bookings if booking.start > schedule.start)}
    if schedule.workdays:
        days = {next_workday(day) for day in days}
    peak = max(
        sum(booking.hours_per_person_day for booking in bookings if booking.start <= day <= booking.end)
        for day in days if day <= schedule.end
    )
    return peak + schedule.hours_per_person_day <= daily_capacity + 1e-9


def employees_over_capacity(tx, employee_ids, schedule, task_id):
    if not employee_ids:
        return set()
    if schedule is None:
        return set(employee_ids)

    rows = tx.run(
        """
        MATCH (p:Person)
        WHERE p.personId IN $ids
        OPTIONAL MATCH (p)-[w:WORK_ON|WORKED_ON]->(active:Task)
        WHERE active.taskId <> $task_id
          AND active.archivedAt IS NULL
          AND active.status IN ['In-Progress', 'In Progress']
          AND active.tStartDate <= $end AND active.tEndDate >= $start
        WITH p, active, max(w.joinedDate) AS joined
        RETURN p.personId AS id, coalesce(toFloat(p.capacity), $default_capacity) AS capacity,
               coalesce(toFloat(p.available), 100.0) AS availability,
               collect(CASE WHEN active IS NOT NULL THEN {
                   start: active.tStartDate, end: active.tEndDate,
                   hours: active.workloadHours, team_size: active.teamSize, joined: joined
               } END) AS bookings
        """,
        ids=employee_ids, task_id=task_id, start=schedule.start, end=schedule.end,
        default_capacity=DEFAULT_WEEKLY_CAPACITY,
    )
    conflicts = set(employee_ids)
    for row in rows:
        bookings = []
        for booking in row["bookings"]:
            joined = booking.pop("joined")
            whole = Schedule.from_values(**booking)
            # A replacement member is only booked from the day they joined.
            part = whole.remaining(joined.to_native()) if whole and joined else whole
            if part or not whole:
                bookings.append(part)
        if all(bookings) and fits_capacity(schedule, bookings, row["capacity"], row["availability"]):
            conflicts.remove(row["id"])
    return conflicts
