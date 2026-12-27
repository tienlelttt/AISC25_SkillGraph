
import uuid
from collections import defaultdict

from fastapi import HTTPException

from skillgraph.services.capacity import Schedule, employees_over_capacity
from skillgraph.services.skill_scores import APPLY_SKILL_POINTS, MAX_SKILL_LEVEL
from skillgraph.services.team_optimizer import calculate_final_match_score, get_task_requirements_and_candidates


ASSIGNABLE_STATUSES = {"Planning", "Pending"}
ACTIVE_STATUSES = {"In-Progress", "In Progress"}


def lock_task(tx, task_id):
    record = tx.run(
        """
        MATCH (t:Task {taskId: $id})
        SET t.writeLock = true
        REMOVE t.writeLock
        RETURN t
        """,
        id=task_id,
    ).single()
    if not record or record["t"].get("archivedAt") is not None:
        raise HTTPException(404, "Task not found.")
    return record["t"]


def check_project_dates(project_start, project_end, start, end):
    if (project_start and start < project_start.to_native()) or (project_end and end > project_end.to_native()):
        raise HTTPException(422, f"Task dates must be within the project, from {project_start} to {project_end}.")


def require_planning(task):
    if (task.get("status") or "Planning") not in ASSIGNABLE_STATUSES:
        raise HTTPException(409, "This operation requires a task in planning.")


def invalidate_recommendations(tx, task_id):
    tx.run(
        """
        MATCH (t:Task {taskId: $id})
        SET t.revision = $revision
        WITH t
        MATCH (t)-[:HAS_RECOMMENDATION]->(r:Recommendation)
        DETACH DELETE r
        """,
        id=task_id,
        revision=uuid.uuid4().hex,
    ).consume()


def replace_task_skills(tx, task_id, skills):
    require_planning(lock_task(tx, task_id))
    tx.run(
        "MATCH (:Task {taskId: $id})-[r:REQUIRES]->() DELETE r",
        id=task_id,
    ).consume()
    write_task_skills(tx, task_id, skills)


def write_task_skills(tx, task_id, skills):
    tx.run(
        """
        MATCH (t:Task {taskId: $id})
        UNWIND $skills AS item
        // A name typed in another letter case must reuse the skill employees already have.
        OPTIONAL MATCH (known:Skill)
        WHERE toLower(coalesce(known.skill_name, known.skillName)) = toLower(item.skillName)
        WITH t, item, known
        ORDER BY CASE WHEN known.skill_name = item.skillName THEN 0
                      WHEN known.skill_name IS NOT NULL THEN 1 ELSE 2 END, known.skill_name
        WITH t, item, head(collect(known)) AS existing
        FOREACH (_ IN CASE WHEN existing IS NULL THEN [1] ELSE [] END |
            MERGE (:Skill {skill_name: item.skillName})
        )
        WITH t, item, existing
        OPTIONAL MATCH (canonical:Skill {skill_name: item.skillName})
        WITH t, item, coalesce(existing, canonical) AS s
        SET s.skill_type = coalesce(item.skill_type, s.skill_type),
            s.detail_category = coalesce(item.detail_category, s.detail_category)
        MERGE (t)-[r:REQUIRES]->(s)
        SET r.priority = item.priority, r.requiredLevel = item.requiredLevel
        """,
        id=task_id,
        skills=skills,
    ).consume()
    invalidate_recommendations(tx, task_id)


def lock_employees(tx, employee_ids):
    # Serialize capacity checks for overlapping assignments to the same employee.
    members = tx.run(
        """
        UNWIND $members AS id
        MATCH (p:Person {personId: id})
        WITH p ORDER BY p.personId
        SET p.assignmentLock = true
        REMOVE p.assignmentLock
        RETURN p.personId AS id
        """,
        members=employee_ids,
    ).value()
    if len(members) != len(employee_ids):
        raise HTTPException(404, "One or more employees were not found.")


def validate_schedule_change(tx, task, proposed):
    if task.get("status") not in ACTIVE_STATUSES:
        return

    current = Schedule.from_values(
        task.get("tStartDate"), task.get("tEndDate"), task.get("workloadHours"), task.get("teamSize")
    )
    if proposed == current:
        return

    task_id = task["taskId"]
    employee_ids = tx.run(
        """
        MATCH (p:Person)-[:WORK_ON|WORKED_ON]->(:Task {taskId: $id})
        RETURN DISTINCT p.personId
        """,
        id=task_id,
    ).value()
    lock_employees(tx, employee_ids)
    if employees_over_capacity(tx, employee_ids, proposed, task_id):
        raise HTTPException(409, "The new schedule would exceed an assigned employee's capacity.")


def archive_task(tx, task_id):
    lock_task(tx, task_id)
    invalidate_recommendations(tx, task_id)
    tx.run(
        "MATCH (t:Task {taskId: $id}) SET t.archivedAt = datetime()",
        id=task_id,
    ).consume()


def assign_team(tx, task_id, employee_ids):
    task = lock_task(tx, task_id)
    status = task.get("status") or "Planning"
    if status in ACTIVE_STATUSES:
        current = tx.run(
            """
            MATCH (p:Person)-[:WORK_ON|WORKED_ON]->(:Task {taskId: $id})
            RETURN collect(DISTINCT p.personId) AS members
            """,
            id=task_id,
        ).single()["members"]
        if set(current) == set(employee_ids):
            return
    require_planning(task)
    if len(employee_ids) != (task.get("teamSize") or 1):
        raise HTTPException(422, "The number of employees must match the task team size.")

    lock_employees(tx, employee_ids)

    data = get_task_requirements_and_candidates(task_id, tx=tx, employee_ids=employee_ids)
    if data["capacity_conflicts"]:
        raise HTTPException(409, "One or more employees do not have enough capacity during the task dates.")
    candidates = {row["person_id"]: row for row in data["candidates"]}
    if set(candidates) != set(employee_ids):
        raise HTTPException(409, "One or more employees are unavailable or lack a related skill.")

    scores = [
        {
            "id": member,
            "score": calculate_final_match_score([member], [candidates[member]], data["requirements"]),
        }
        for member in employee_ids
    ]
    tx.run(
        """
        MATCH (t:Task {taskId: $id})
        SET t.status = 'In-Progress'
        WITH t
        UNWIND $members AS member
        MATCH (p:Person {personId: member.id})
        MERGE (p)-[w:WORK_ON]->(t)
        SET w.skillMatch = member.score
        """,
        id=task_id,
        members=scores,
    ).consume()


def complete_task(tx, task_id):
    task = lock_task(tx, task_id)
    if task.get("status") == "Completed":
        return {"message": "Task already completed.", "details": ""}
    if task.get("status") not in ACTIVE_STATUSES:
        raise HTTPException(409, "Only an in-progress task can be completed.")

    rows = tx.run(
        """
        MATCH (t:Task {taskId: $id})<-[:WORK_ON|WORKED_ON]-(p:Person)
        WITH DISTINCT t, p
        OPTIONAL MATCH (t)-[r:REQUIRES]->(required:Skill)
        OPTIONAL MATCH (p)-[h:HAS_SKILL]->(owned:Skill)
        WHERE toLower(coalesce(owned.skill_name, owned.skillName)) =
              toLower(coalesce(required.skill_name, required.skillName))
        WITH p, h, max(coalesce(r.priority, 1)) AS priority,
             coalesce(owned.skill_name, owned.skillName) AS name
        RETURN p.personId AS id,
               collect(CASE WHEN h IS NOT NULL THEN {
                   relId: elementId(h), priority: priority, name: name
               } END) AS skills
        """,
        id=task_id,
    ).data()
    if not rows:
        raise HTTPException(409, "The task has no assigned employees.")

    difficulty = task.get("difficulty") or "Medium"
    base = {"Easy": 0.05, "Hard": 0.20}.get(difficulty, 0.10)
    bonuses = [
        {
            "relId": skill["relId"], "employeeId": row["id"], "name": skill["name"],
            "points": round(base * {2: 1.25, 3: 1.5}.get(skill["priority"], 1), 4),
        }
        for row in rows for skill in row["skills"]
    ]
    awards = tx.run(
        f"""
        UNWIND $bonuses AS bonus
        MATCH ()-[h:HAS_SKILL]->()
        WHERE elementId(h) = bonus.relId
        WITH h, bonus, bonus.points AS points ORDER BY bonus.relId
        {APPLY_SKILL_POINTS}
        RETURN bonus.employeeId AS employeeId, bonus.name AS name, awarded
        """,
        bonuses=bonuses, maxLevel=MAX_SKILL_LEVEL,
    ).data()
    gains = defaultdict(list)
    for award in awards:
        if award["awarded"] > 0:
            gains[award["employeeId"]].append(f"{award['name']} (+{award['awarded']:g})")

    members = []
    for row in sorted(rows, key=lambda row: row["id"]):
        feedback = f"Completed '{task.get('taskName', task_id)}' ({difficulty})."
        if gains[row["id"]]:
            feedback += " Gains: " + ", ".join(sorted(set(gains[row["id"]])))
        members.append({"id": row["id"], "feedback": feedback})

    tx.run(
        """
        MATCH (t:Task {taskId: $id})
        SET t.status = 'Completed'
        WITH t
        UNWIND $members AS member
        MATCH (:Person {personId: member.id})-[w:WORK_ON|WORKED_ON]->(t)
        SET w.feedback = member.feedback, w.completionDate = date()
        """,
        id=task_id,
        members=members,
    ).consume()
    updated = sum(award["awarded"] > 0 for award in awards)
    return {"message": f"Task completed. Updated {updated} skill scores.", "details": ""}
