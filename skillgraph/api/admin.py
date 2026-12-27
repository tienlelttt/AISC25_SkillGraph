from contextlib import contextmanager
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from skillgraph.api.auth import PROJECT_MANAGER, Driver, require_admin
from skillgraph.config import DATABASE
from skillgraph.schemas import (
    AccountPassword,
    AccountStatus,
    CreateAccountRequest,
    EmployeeRow,
    EmployeeStatus,
    EmployeeUpdate,
    ProjectManagerRequest,
)
from skillgraph.services.task_service import lock_employees
from skillgraph.tools.database_admin import import_employee_records, parse_csv, save_account, write_employees

CSV_LIMIT = 2 * 1024 * 1024
router = APIRouter(prefix="/api/admin", dependencies=[Depends(require_admin)])
Admin = Annotated[dict, Depends(require_admin)]


@contextmanager
def admin_session(driver):
    """Report the rules shared with the command line tools as invalid input."""
    try:
        with driver.session(database=DATABASE) as session:
            yield session
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/employees")
def get_employees(driver: Driver):
    with admin_session(driver) as session:
        return session.run(
            """
            MATCH (p:Person)
            OPTIONAL MATCH (a:Account)-[:FOR_EMPLOYEE]->(p)
            RETURN p.personId AS personId, p.personName AS personName, p.gmail AS gmail,
                   p.position AS position, p.department AS department, p.competencyLevels AS competencyLevels,
                   p.experienceYears AS experienceYears, p.costPerHour AS costPerHour,
                   p.capacity AS capacity, p.available AS available, p.certification AS certification,
                   p.deactivatedAt IS NULL AS active, count(a) > 0 AS hasAccount
            ORDER BY personName, personId
            """
        ).data()


@router.post("/employees")
def create_employee(employee: EmployeeRow, driver: Driver):
    with admin_session(driver) as session:
        if session.run("MATCH (p:Person {personId: $id}) RETURN p.personId", id=employee.personId).single():
            raise HTTPException(409, "An employee already uses this ID.")
        write_employees(session, [employee.model_dump(exclude_none=True)])
    return {"message": "Employee added."}


@router.put("/employees/{employee_id}")
def update_employee(employee_id: str, employee: EmployeeUpdate, driver: Driver):
    with admin_session(driver) as session:
        if not session.run("MATCH (p:Person {personId: $id}) RETURN p.personId", id=employee_id).single():
            raise HTTPException(404, "Employee not found.")
        # Fields sent as null are cleared, fields left out keep their value.
        write_employees(session, [{**employee.model_dump(exclude_unset=True), "personId": employee_id}])
    return {"message": "Employee updated."}


@router.post("/employees/import")
def import_employee_files(driver: Driver, people: UploadFile, skills: UploadFile | None = None):
    def read(upload):
        content = upload.file.read(CSV_LIMIT + 1)
        if len(content) > CSV_LIMIT:
            raise HTTPException(413, "Each CSV file must be at most 2 MiB.")
        name = upload.filename or "employees.csv"
        return name, parse_csv(name, content)

    with admin_session(driver) as session:
        count, ratings, unlisted = import_employee_records(session, read(people), read(skills) if skills else None)
    if not count:
        raise HTTPException(422, "The employee file has no records.")
    return {"message": f"Imported {count} employees and {ratings} skill ratings.", "unlistedSkills": unlisted}


def write_employee_status(tx, employee_id, active, admin):
    # The same lock guards assignments, so nobody can join a task while being deactivated.
    lock_employees(tx, [employee_id])
    if active:
        tx.run("MATCH (p:Person {personId: $id}) REMOVE p.deactivatedAt", id=employee_id).consume()
        return
    tasks = tx.run(
        """
        MATCH (:Person {personId: $id})-[:WORK_ON|WORKED_ON]->(t:Task)
        WHERE t.archivedAt IS NULL AND t.status IN ['In-Progress', 'In Progress']
        RETURN DISTINCT t.taskName
        """,
        id=employee_id,
    ).value()
    if tasks:
        raise HTTPException(
            409, f"Ask the project manager to replace this employee first. Tasks in progress: {', '.join(tasks)}."
        )
    tx.run(
        "MATCH (p:Person {personId: $id}) SET p.deactivatedAt = coalesce(p.deactivatedAt, datetime())",
        id=employee_id,
    ).consume()
    for email in tx.run(
        "MATCH (a:Account)-[:FOR_EMPLOYEE]->(:Person {personId: $id}) RETURN a.email", id=employee_id
    ).value():
        write_account_lock(tx, email, True, admin)


@router.put("/employees/{employee_id}/status")
def set_employee_status(employee_id: str, data: EmployeeStatus, driver: Driver, admin: Admin):
    with admin_session(driver) as session:
        session.execute_write(write_employee_status, employee_id, data.active, admin["email"])
    return {"message": "Employee reactivated. Unlock the account if needed." if data.active else "Employee deactivated."}


@router.get("/accounts")
def get_accounts(driver: Driver):
    with admin_session(driver) as session:
        return session.run(
            """
            MATCH (a:Account)
            OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(p:Person)
            RETURN a.email AS email, coalesce(p.personName, a.displayName) AS displayName, a.role AS role,
                   p.personId AS personId, a.lockedAt IS NOT NULL AS locked,
                   COUNT { (a)-[:MANAGES]->(j:Project) WHERE j.archivedAt IS NULL } AS projects
            ORDER BY role, displayName, email
            """
        ).data()


@router.post("/accounts")
def create_account(data: CreateAccountRequest, driver: Driver):
    with admin_session(driver) as session:
        save_account(session, data.email, data.password, data.displayName, data.personId, data.role, create_only=True)
    return {"message": "Account created."}


@router.put("/accounts/password")
def reset_password(data: AccountPassword, driver: Driver):
    with admin_session(driver) as session:
        account = session.run(
            """
            MATCH (a:Account {email: $email})
            OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(p:Person)
            RETURN a.displayName AS name, a.role AS role, p.personId AS personId
            """,
            email=data.email.casefold(),
        ).single()
        if not account:
            raise HTTPException(404, "Account not found.")
        save_account(session, data.email, data.password, account["name"], account["personId"], account["role"])
    return {"message": "Password changed. The account must sign in again."}


def write_account_lock(tx, email, locked, admin):
    row = tx.run(
        """
        MATCH (a:Account {email: $email})
        SET a.sessionLock = true
        REMOVE a.sessionLock
        WITH a
        OPTIONAL MATCH (a)-[:FOR_EMPLOYEE]->(p:Person)
        RETURN p.deactivatedAt IS NOT NULL AS inactive
        """,
        email=email,
    ).single()
    if not row:
        raise HTTPException(404, "Account not found.")
    if not locked:
        if row["inactive"]:
            raise HTTPException(409, "Reactivate the employee before unlocking the account.")
        tx.run("MATCH (a:Account {email: $email}) REMOVE a.lockedAt, a.lockedBy", email=email).consume()
        return
    tx.run(
        """
        MATCH (a:Account {email: $email})
        SET a.lockedBy = CASE WHEN a.lockedAt IS NULL THEN $admin ELSE a.lockedBy END,
            a.lockedAt = coalesce(a.lockedAt, datetime())
        WITH a
        MATCH (a)-[:HAS_SESSION]->(s:AuthSession)
        DETACH DELETE s
        """,
        email=email, admin=admin,
    ).consume()


@router.put("/accounts/status")
def set_account_status(data: AccountStatus, driver: Driver, admin: Admin):
    email = data.email.casefold()
    if data.locked and email == admin["email"]:
        raise HTTPException(409, "You cannot lock your own account.")
    with admin_session(driver) as session:
        session.execute_write(write_account_lock, email, data.locked, admin["email"])
    return {"message": "Account locked." if data.locked else "Account unlocked."}


@router.get("/projects")
def get_projects(driver: Driver):
    with admin_session(driver) as session:
        return session.run(
            """
            MATCH (p:Project) WHERE p.archivedAt IS NULL
            OPTIONAL MATCH (a:Account)-[:MANAGES]->(p)
            WITH p, a
            CALL (p) {
                OPTIONAL MATCH (p)-[:CONTAIN_TASK]->(t:Task) WHERE t.archivedAt IS NULL
                RETURN count(t) AS tasks, count(CASE WHEN t.status = 'Completed' THEN 1 END) AS done
            }
            CALL (p) {
                MATCH (p)-[:CONTAIN_TASK]->(t:Task)<-[:WORK_ON|WORKED_ON]-(m:Person)
                WHERE t.archivedAt IS NULL
                WITH m, max(CASE WHEN t.status IN ['In-Progress', 'In Progress'] THEN 1 ELSE 0 END) AS working
                ORDER BY working DESC, m.personName
                RETURN collect({
                    personId: m.personId, personName: m.personName,
                    position: m.position, working: working = 1
                }) AS members
            }
            RETURN p.projectId AS projectId, p.projectName AS projectName, p.clientName AS clientName,
                   toString(p.pStartDate) AS startDate, toString(p.pEndDate) AS endDate,
                   a.email AS managerEmail, a.displayName AS managerName, tasks, done, members
            ORDER BY managerEmail IS NOT NULL, projectName, projectId
            """
        ).data()


def write_project_manager(tx, project_id, email, admin):
    project = tx.run(
        """
        MATCH (p:Project {projectId: $id}) WHERE p.archivedAt IS NULL
        SET p.writeLock = true
        REMOVE p.writeLock
        RETURN p.projectId
        """,
        id=project_id,
    ).single()
    if not project:
        raise HTTPException(404, "Project not found.")
    changed = tx.run(
        """
        MATCH (a:Account {email: $email, role: $role}), (p:Project {projectId: $id})
        WHERE a.lockedAt IS NULL
        OPTIONAL MATCH (:Account)-[old:MANAGES]->(p)
        WITH a, p, collect(old) AS previous
        FOREACH (link IN previous | DELETE link)
        CREATE (a)-[:MANAGES {assignedAt: datetime(), assignedBy: $admin}]->(p)
        RETURN a.email
        """,
        id=project_id, email=email, role=PROJECT_MANAGER, admin=admin,
    ).single()
    if not changed:
        raise HTTPException(422, "Choose an active project manager account.")


@router.put("/projects/{project_id}/manager")
def set_project_manager(project_id: str, data: ProjectManagerRequest, driver: Driver, admin: Admin):
    with admin_session(driver) as session:
        session.execute_write(write_project_manager, project_id, data.email.casefold(), admin["email"])
    return {"message": "Project manager changed."}
