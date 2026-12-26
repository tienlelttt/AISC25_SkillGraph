
import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.local")
load_dotenv(ROOT / ".env")

DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


def create_driver():
    uri = os.getenv("NEO4J_URI")
    password = os.getenv("NEO4J_PASSWORD")
    if not uri or not password:
        return None
    return GraphDatabase.driver(
        uri,
        auth=(os.getenv("NEO4J_USER", "neo4j"), password),
        connection_timeout=5,
        connection_acquisition_timeout=10,
        max_transaction_retry_time=5,
    )


def require_driver():
    driver = create_driver()
    if driver is None:
        raise SystemExit("Set NEO4J_URI and NEO4J_PASSWORD in .env.local first.")
    return driver


# The Employee Hub shows remaining capacity on the current date.
AVAILABILITY = """
CALL (p) {
    OPTIONAL MATCH (p)-[:WORK_ON|WORKED_ON]->(active:Task)
    WHERE active.archivedAt IS NULL
      AND active.status IN ['In-Progress', 'In Progress']
      AND active.tStartDate <= date() AND active.tEndDate >= date()
    WITH DISTINCT p, active, duration.inDays(active.tStartDate, active.tEndDate).days + 1 AS days
    // Monday to Friday, as in Schedule.workdays. Weekend-only tasks use calendar days.
    WITH p, active, days, days / 7 * 5 +
        size([i IN range(1, coalesce(days, 0) % 7) WHERE (active.tStartDate.dayOfWeek + i - 2) % 7 < 5]) AS workdays
    WITH p, sum(CASE WHEN active IS NOT NULL THEN
        5.0 * coalesce(toFloat(active.workloadHours), 0) /
        (CASE WHEN coalesce(active.teamSize, 1) > 0 THEN coalesce(active.teamSize, 1) ELSE 1 END *
         CASE WHEN workdays > 0 THEN workdays ELSE days END)
        ELSE 0 END) AS weeklyLoad
    WITH weeklyLoad, coalesce(toFloat(p.capacity), 40) AS capacity,
         coalesce(toFloat(p.available), 100.0) AS availabilityLimit
    WITH weeklyLoad, capacity, CASE WHEN availabilityLimit > 100 THEN 100 ELSE availabilityLimit END AS availabilityLimit
    RETURN CASE WHEN capacity <= 0 OR availabilityLimit <= 0 THEN 0.0
                WHEN weeklyLoad >= capacity * availabilityLimit / 100 THEN 0.0
                ELSE round(availabilityLimit - 100.0 * weeklyLoad / capacity, 2) END AS availability
}
"""
