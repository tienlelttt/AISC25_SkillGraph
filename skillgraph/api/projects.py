import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from skillgraph.api.auth import Driver, require_owner, require_pm
from skillgraph.config import DATABASE
from skillgraph.schemas import AddTaskRequest, CreateProjectRequest
from skillgraph.services.task_service import archive_task, check_project_dates

router = APIRouter(prefix="/api", dependencies=[Depends(require_owner)])
Manager = Annotated[dict, Depends(require_pm)]


@router.get("/projects")
def get_projects(driver: Driver, account: Manager):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (:Account {email: $email})-[:MANAGES]->(p:Project)
            WHERE p.archivedAt IS NULL
            OPTIONAL MATCH (p)-[:CONTAIN_TASK]->(t:Task)
            WHERE t.archivedAt IS NULL
            WITH p, count(t) AS total, count(CASE WHEN t.status = 'Completed' THEN 1 END) AS done,
                 count(CASE WHEN t.status IN ['In-Progress', 'In Progress'] THEN 1 END) AS active
            RETURN p.projectId AS projectId, p.projectName AS projectName,
                   CASE WHEN total > 0 AND done = total THEN 'Completed'
                        WHEN done > 0 OR active > 0 THEN 'In Progress'
                        ELSE 'Planning' END AS status,
                   CASE WHEN total > 0 THEN 100.0 * done / total ELSE 0 END AS progressPercent,
                   total AS totalRequired, done AS totalSatisfied
            ORDER BY p.projectName, p.projectId
            """,
            email=account["email"],
        ).data()


def write_tasks(tx, project_id, tasks):
    row = tx.run(
        """
        MATCH (p:Project {projectId: $id})
        SET p.writeLock = true
        REMOVE p.writeLock
        RETURN p.archivedAt AS archivedAt, p.pStartDate AS startDate, p.pEndDate AS endDate
        """,
        id=project_id,
    ).single()
    if not row or row["archivedAt"] is not None:
        raise HTTPException(404, "Project not found.")
    for task in tasks:
        check_project_dates(row["startDate"], row["endDate"], task["startDate"], task["endDate"])
    if tasks:
        tx.run(
            """
            MATCH (p:Project {projectId: $id})
            UNWIND $tasks AS task
            CREATE (p)-[:CONTAIN_TASK]->(:Task {
                taskId: task.taskId, taskName: task.taskName, teamSize: task.teamSize,
                workloadHours: task.workloadHours, difficulty: task.difficulty,
                tStartDate: task.startDate, tEndDate: task.endDate, status: 'Planning'
            })
            """,
            id=project_id, tasks=tasks,
        ).consume()


@router.post("/createProject")
def create_project(project: CreateProjectRequest, driver: Driver, account: Manager):
    project_id = f"P-{uuid.uuid4().hex}"
    tasks = [
        {**task.model_dump(), "taskId": f"{project_id}-T{index}"}
        for index, task in enumerate(project.tasks, 1)
    ]

    def write(tx):
        tx.run(
            """
            MATCH (a:Account {email: $email})
            CREATE (a)-[:MANAGES {assignedAt: datetime(), assignedBy: $email}]->(:Project {
                projectId: $id, projectName: $projectName, clientName: $clientName,
                description: $projectDesc, domain: $domain, budget: $budget,
                pStartDate: $startDate, pEndDate: $endDate, status: 'Planning'
            })
            """,
            id=project_id, email=account["email"], **project.model_dump(exclude={"tasks"}),
        ).consume()
        write_tasks(tx, project_id, tasks)

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)
    return {"message": "Project created successfully.", "projectId": project_id}


@router.get("/project/{project_id}/tasks")
def get_project_tasks(project_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        row = session.run(
            """
            MATCH (p:Project {projectId: $id})
            WHERE p.archivedAt IS NULL
            OPTIONAL MATCH (p)-[:CONTAIN_TASK]->(t:Task)
            WHERE t.archivedAt IS NULL
            WITH p, t ORDER BY t.tStartDate, t.taskId
            RETURN p.projectId, collect(CASE WHEN t IS NOT NULL THEN {
                taskId: t.taskId, taskName: t.taskName, status: coalesce(t.status, 'Planning'),
                teamSize: t.teamSize, startDate: toString(t.tStartDate), endDate: toString(t.tEndDate)
            } END) AS tasks
            """,
            id=project_id,
        ).single()
    if not row:
        raise HTTPException(404, "Project not found.")
    return row["tasks"]


@router.post("/project/{project_id}/addTask")
def add_task(project_id: str, task: AddTaskRequest, driver: Driver):
    task_id = f"{project_id}-T-{uuid.uuid4().hex}"
    with driver.session(database=DATABASE) as session:
        session.execute_write(write_tasks, project_id, [{**task.model_dump(), "taskId": task_id}])
    return {"message": "Task added.", "taskId": task_id}


@router.delete("/project/{project_id}")
def delete_project(project_id: str, driver: Driver):
    def write(tx):
        write_tasks(tx, project_id, [])
        task_ids = tx.run(
            """
            MATCH (p:Project {projectId: $id})-[:CONTAIN_TASK]->(t:Task)
            WHERE t.archivedAt IS NULL AND NOT EXISTS {
                MATCH (other:Project)-[:CONTAIN_TASK]->(t)
                WHERE other <> p AND other.archivedAt IS NULL
            }
            RETURN DISTINCT t.taskId ORDER BY t.taskId
            """,
            id=project_id,
        ).value()
        for task_id in task_ids:
            archive_task(tx, task_id)
        tx.run(
            "MATCH (p:Project {projectId: $id}) SET p.archivedAt = datetime()",
            id=project_id,
        ).consume()

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)
    return {"message": "Project archived. Work history was retained."}
