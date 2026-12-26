
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from itertools import accumulate
from math import isfinite

from neo4j.time import Date

DAYS_PER_WEEK = 7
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
    def hours_per_person_day(self):
        return self.hours / self.team_size / ((self.end - self.start).days + 1)


def fits_capacity(schedule, existing, weekly_capacity, availability_percent=100.0):
    daily_capacity = weekly_capacity * min(max(availability_percent, 0), 100) / 100 / DAYS_PER_WEEK
    if daily_capacity <= 0:
        return False

    # Demand only changes on the first and last day of an overlapping booking.
    changes = defaultdict(float, {schedule.start: 0.0})
    for booking in existing:
        first_day = max(schedule.start, booking.start)
        last_day = min(schedule.end, booking.end)
        if first_day > last_day:
            continue
        changes[first_day] += booking.hours_per_person_day
        if last_day < schedule.end:
            changes[last_day + timedelta(days=1)] -= booking.hours_per_person_day

    peak = max(accumulate(changes[day] for day in sorted(changes)))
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
        OPTIONAL MATCH (p)-[:WORK_ON|WORKED_ON]->(active:Task)
        WHERE active.taskId <> $task_id
          AND active.archivedAt IS NULL
          AND active.status IN ['In-Progress', 'In Progress']
          AND active.tStartDate <= $end AND active.tEndDate >= $start
        WITH DISTINCT p, active
        RETURN p.personId AS id, coalesce(toFloat(p.capacity), $default_capacity) AS capacity,
               coalesce(toFloat(p.available), 100.0) AS availability,
               collect(CASE WHEN active IS NOT NULL THEN {
                   start: active.tStartDate, end: active.tEndDate,
                   hours: active.workloadHours, team_size: active.teamSize
               } END) AS bookings
        """,
        ids=employee_ids, task_id=task_id, start=schedule.start, end=schedule.end,
        default_capacity=DEFAULT_WEEKLY_CAPACITY,
    )
    conflicts = set(employee_ids)
    for row in rows:
        bookings = [Schedule.from_values(**booking) for booking in row["bookings"]]
        if all(bookings) and fits_capacity(schedule, bookings, row["capacity"], row["availability"]):
            conflicts.remove(row["id"])
    return conflicts
