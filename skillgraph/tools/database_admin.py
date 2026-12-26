
import argparse
import csv
from getpass import getpass
from pathlib import Path

from pydantic import ValidationError

from skillgraph.api.auth import PASSWORDS
from skillgraph.config import DATABASE, ROOT, require_driver
from skillgraph.schemas import EmployeeRow, EmployeeSkillRow
from skillgraph.services.skill_analysis import ONTOLOGY

DATA = ROOT / "data" / "sample"
SCHEMA = (
    ("person_id", "Person", "personId"),
    ("project_id", "Project", "projectId"),
    ("task_id", "Task", "taskId"),
    ("skill_name", "Skill", "skill_name"),
    ("account_email", "Account", "email"),
    ("session_token_hash", "AuthSession", "tokenHash"),
    ("request_id", "Request", "requestId"),
)

SEED = (
    ("people", """
        MERGE (p:Person {personId: row.personId})
        ON CREATE SET p += row, p.available = toFloat(row.available),
            p.capacity = toFloat(row.capacity), p.experienceYears = toFloat(row.experienceYears),
            p.costPerHour = toFloat(row.costPerHour)
        RETURN count(p) AS imported
    """),
    ("projects", """
        MERGE (p:Project {projectId: row.projectId})
        ON CREATE SET p += row, p.budget = toFloat(row.budget),
            p.pStartDate = date(row.pStartDate), p.pEndDate = date(row.pEndDate)
        RETURN count(p) AS imported
    """),
    ("tasks", """
        MERGE (t:Task {taskId: row.taskId})
        ON CREATE SET t += row, t.tStartDate = date(row.tStartDate), t.tEndDate = date(row.tEndDate),
            t.teamSize = toInteger(row.teamSize), t.workloadHours = toFloat(row.workloadHours)
        RETURN count(t) AS imported
    """),
    ("skills", """
        MERGE (s:Skill {skill_name: row.skill_name})
        ON CREATE SET s += row
        RETURN count(s) AS imported
    """),
    ("rel_person_has_skill", """
        MATCH (p:Person {personId: row.personId}), (s:Skill {skill_name: row.skill_name})
        MERGE (p)-[r:HAS_SKILL]->(s)
        ON CREATE SET r.levelSkill = toFloat(row.levelSkill), r.lastUsedDate = date(row.lastUsedDate)
        RETURN count(r) AS imported
    """),
    ("rel_task_requires_skill", """
        MATCH (t:Task {taskId: row.taskId}), (s:Skill {skill_name: row.skill_name})
        MERGE (t)-[r:REQUIRES]->(s)
        ON CREATE SET r.requiredLevel = toFloat(row.requiredLevel), r.priority = toInteger(row.priority)
        RETURN count(r) AS imported
    """),
    ("rel_person_worked_on_task", """
        MATCH (p:Person {personId: row.personId}), (t:Task {taskId: row.taskId})
        MERGE (p)-[r:WORKED_ON]->(t)
        RETURN count(r) AS imported
    """),
    ("rel_project_contains_task", """
        MATCH (p:Project {projectId: row.projectId}), (t:Task {taskId: row.taskId})
        MERGE (p)-[r:CONTAIN_TASK]->(t)
        RETURN count(r) AS imported
    """),
    ("rel_skill_is_equivalent", """
        MATCH (a:Skill {skill_name: row.skill_name_1}), (b:Skill {skill_name: row.skill_name_2})
        MERGE (a)-[r:IS_EQUIVALENT_TO]->(b)
        ON CREATE SET r.equivalenceScore = toFloat(row.equivalenceScore)
        RETURN count(r) AS imported
    """),
)


def create_schema(session):
    for name, label, field in SCHEMA:
        session.run(
            f"CREATE CONSTRAINT {name} IF NOT EXISTS FOR (n:{label}) REQUIRE n.{field} IS UNIQUE"
        ).consume()


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    for number, row in enumerate(rows, 1):
        if None in row:
            raise ValueError(f"{path.name}, record {number}: more values than columns.")
    return [
        {field: value.strip() if value and value.strip() else None for field, value in row.items()}
        for row in rows
    ]


def seed_sample_data(session):
    data = {table: read_csv(DATA / f"{table}.csv") for table, _ in SEED}

    names = {
        row["skill_name"].casefold(): ONTOLOGY.get(row["skill_name"].casefold(), row)["skill_name"]
        for row in data["skills"]
    }
    for rows in data.values():
        for row in rows:
            for field in ("skill_name", "skill_name_1", "skill_name_2"):
                if field in row:
                    row[field] = names[row[field].casefold()]

    def write(tx):
        for table, query in SEED:
            rows = data[table]
            count = tx.run("UNWIND $rows AS row\n" + query, rows=rows).single()["imported"]
            if count != len(rows):
                raise ValueError(f"{table}: matched {count} of {len(rows)} source rows.")

    session.execute_write(write)
    return {table: len(rows) for table, rows in data.items()}


def read_employee_rows(path, model, key):
    rows, seen = [], set()
    for number, raw in enumerate(read_csv(path), 1):
        try:
            row = model.model_validate({field: value for field, value in raw.items() if value}).model_dump(exclude_none=True)
        except ValidationError as exc:
            failure = exc.errors()[0]
            field = ".".join(map(str, failure["loc"]))
            raise ValueError(f"{path.name}, record {number}: {field}: {failure['msg']}") from exc
        identity = tuple(row[field].casefold() for field in key)
        if identity in seen:
            raise ValueError(f"{path.name}, record {number}: duplicate {', '.join(key)}.")
        seen.add(identity)
        rows.append(row)
    return rows


def import_employees(session, people_path, skills_path=None):
    people = read_employee_rows(people_path, EmployeeRow, ("personId",))
    ratings = read_employee_rows(skills_path, EmployeeSkillRow, ("personId", "skill_name")) if skills_path else []

    def write(tx):
        # Certificates and scores change inside the app, so a later import must not reset them.
        tx.run(
            """
            UNWIND $rows AS row
            MERGE (p:Person {personId: row.personId})
            WITH p, row, coalesce(p.certification, row.certification) AS certification
            SET p += row, p.certification = certification
            """,
            rows=people,
        ).consume()
        shared = tx.run(
            """
            MATCH (p:Person) WHERE p.gmail IS NOT NULL
            WITH toLower(trim(p.gmail)) AS email, count(*) AS people WHERE people > 1
            RETURN email LIMIT 1
            """
        ).single()
        if shared:
            raise ValueError(f"More than one employee uses the email {shared['email']}.")

        names = {
            name.casefold(): name
            for name in tx.run("MATCH (s:Skill) WHERE s.skill_name IS NOT NULL RETURN s.skill_name").value()
        }
        added = {}
        rows = []
        for row in ratings:
            key = row["skill_name"].casefold()
            if key not in names:
                standard = ONTOLOGY.get(key, row)
                names[key] = standard["skill_name"]
                added[key] = {field: standard.get(field) for field in ("skill_name", "skill_type", "detail_category")}
            rows.append({"lastUsedDate": None, **row, "skill_name": names[key]})
        tx.run("UNWIND $rows AS row CREATE (s:Skill) SET s = row", rows=list(added.values())).consume()
        unknown = {row["personId"] for row in rows} - set(tx.run("MATCH (p:Person) RETURN p.personId").value())
        if unknown:
            raise ValueError(f"Skill ratings refer to unknown employees: {', '.join(sorted(unknown))}.")
        tx.run(
            """
            UNWIND $rows AS row
            MATCH (p:Person {personId: row.personId}), (s:Skill {skill_name: row.skill_name})
            MERGE (p)-[r:HAS_SKILL]->(s)
            ON CREATE SET r.levelSkill = row.levelSkill, r.lastUsedDate = row.lastUsedDate
            """,
            rows=rows,
        ).consume()
        return sorted(skill["skill_name"] for key, skill in added.items() if key not in ONTOLOGY)

    return len(people), len(ratings), session.execute_write(write)


def save_account(session, email, password, display_name, person_id=None):
    email = email.strip().casefold()
    if "@" not in email or len(email) > 254:
        raise ValueError("Enter a valid account email address.")
    if not 12 <= len(password) <= 256:
        raise ValueError("Use a password from 12 to 256 characters.")
    password_hash = PASSWORDS.hash(password)

    def write(tx):
        role = "Employee" if person_id else "Project Manager"
        if person_id:
            person = tx.run(
                """
                MATCH (p:Person {personId: $id})
                WHERE toLower(trim(p.gmail)) = $email
                RETURN p.personName AS name
                """,
                id=person_id, email=email,
            ).single()
            if not person:
                raise ValueError("The employee ID and email must match an existing person.")

        row = tx.run(
            """
            MERGE (a:Account {email: $email})
            ON CREATE SET a.role = $role
            SET a.accountLock = true
            REMOVE a.accountLock
            WITH a WHERE a.role = $role
            OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(existing:Person)
            WITH a, existing
            WHERE existing IS NULL OR existing.personId = $id
            SET a.passwordHash = $passwordHash, a.displayName = $name
            WITH a
            OPTIONAL MATCH (a)-[:HAS_SESSION]->(s:AuthSession)
            WITH a, collect(s) AS sessions
            FOREACH (s IN sessions | DETACH DELETE s)
            RETURN a.email AS email
            """,
            email=email, role=role, id=person_id, passwordHash=password_hash, name=display_name,
        ).single()
        if not row:
            raise ValueError("An account already uses this email with a different role or employee ID.")

        if person_id:
            tx.run(
                """
                MATCH (a:Account {email: $email}), (p:Person {personId: $id})
                MERGE (a)-[:FOR_EMPLOYEE]->(p)
                """,
                email=email, id=person_id,
            ).consume()

    session.execute_write(write)


def main():
    parser = argparse.ArgumentParser(description="Initialize the SkillGraph database and manage accounts.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init", help="Create constraints without changing existing data.")
    subparsers.add_parser("seed", help="Import bundled CSV data without overwriting existing records.")
    employees = subparsers.add_parser("employees", help="Create or update employees from CSV files.")
    employees.add_argument("people", type=Path, help="CSV with the columns of data/sample/people.csv.")
    employees.add_argument("--skills", type=Path, help="CSV with the columns of data/sample/rel_person_has_skill.csv.")
    account = subparsers.add_parser("account", help="Create an account or reset its password.")
    account.add_argument("--email", required=True)
    account.add_argument("--name", default="Project Manager")
    account.add_argument("--person-id", help="Set for employee accounts. The email must match the employee.")
    args = parser.parse_args()
    password = None
    if args.command == "account":
        password = getpass("Password: ")
        if password != getpass("Confirm password: "):
            parser.error("Passwords do not match.")

    try:
        with require_driver() as driver, driver.session(database=DATABASE) as session:
            create_schema(session)
            if args.command == "seed":
                for table, count in seed_sample_data(session).items():
                    print(f"{table}: {count}")
            elif args.command == "employees":
                people, ratings, unlisted = import_employees(session, args.people, args.skills)
                print(f"Employees: {people}. Skill ratings: {ratings}.")
                if unlisted:
                    print(f"New skills outside the skill dictionary, check the spelling: {', '.join(unlisted)}")
            elif args.command == "account":
                save_account(session, args.email, password, args.name, args.person_id)
                print(f"Account ready: {args.email}")
            else:
                print(f"Schema ready: {DATABASE}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
