from fastapi import APIRouter, Depends, HTTPException, Request

from skillgraph.api.auth import Driver, require_owner, require_pm
from skillgraph.config import DATABASE
from skillgraph.schemas import (
    AddTaskRequest,
    AssignTeamRequest,
    ChatAnalyzeRequest,
    ReplaceMemberRequest,
    SaveSkillsBulkRequest,
    SkillBulkItem,
)
from skillgraph.services.capacity import Schedule
from skillgraph.services.skill_analysis import ONTOLOGY, analyze_skills
from skillgraph.services.task_service import (
    ASSIGNABLE_STATUSES,
    archive_task,
    assign_team,
    check_project_dates,
    complete_task,
    find_replacements,
    invalidate_recommendations,
    lock_task,
    project_costs,
    replace_member,
    replace_task_skills,
    require_planning,
    validate_schedule_change,
    write_task_skills,
)
from skillgraph.services.team_optimizer import (
    calculate_final_match_score,
    estimate_cost,
    get_task_requirements_and_candidates,
    save_recommendations_to_neo4j,
    solve_team_optimization_milp,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_owner)])
STRATEGIES = (
    ("coverage_team", "Best Coverage Team", "Đội hình bao phủ kỹ năng tốt nhất."),
    ("cost_effective_team", "Cost Effective Team", "Chi phí thấp nhất với độ phù hợp từ 60%."),
    ("balanced_team", "Balanced Team", "Cân bằng giữa chi phí và kỹ năng."),
)


def get_task_record(session, task_id):
    row = session.run(
        """
        MATCH (t:Task {taskId: $id})
        WHERE t.archivedAt IS NULL
        OPTIONAL MATCH (t)-[r:REQUIRES]->(s:Skill)
        WITH t, r, s ORDER BY r.priority DESC, coalesce(s.skill_name, s.skillName)
        RETURN t.taskName AS taskName, coalesce(t.status, 'Planning') AS status,
               coalesce(t.teamSize, 1) AS teamSize, coalesce(t.workloadHours, 0) AS workloadHours,
               coalesce(t.difficulty, 'Medium') AS difficulty,
               toString(t.tStartDate) AS startDate, toString(t.tEndDate) AS endDate,
               collect(CASE WHEN s IS NOT NULL THEN {
                   skillName: coalesce(s.skill_name, s.skillName), priority: coalesce(r.priority, 1),
                   requiredLevel: coalesce(r.requiredLevel, 3.0),
                   skill_type: s.skill_type, detail_category: s.detail_category
               } END) AS skills
        """,
        id=task_id,
    ).single()
    if not row:
        raise HTTPException(404, "Task not found.")
    return row.data()


def normalize_skill(skill):
    item = skill.model_dump()
    standard = ONTOLOGY.get(skill.skillName.casefold())
    if standard:
        item.update({
            "skillName": standard["skill_name"],
            "skill_type": standard["skill_type"],
            "detail_category": standard["detail_category"],
        })
    return item


@router.get("/task/{task_id}/skills")
def get_task_skills(task_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return get_task_record(session, task_id)["skills"]


@router.post("/task/{task_id}/skill")
def upsert_task_skill(task_id: str, data: SkillBulkItem, driver: Driver):
    def write(tx):
        require_planning(lock_task(tx, task_id))
        write_task_skills(tx, task_id, [normalize_skill(data)])

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)
    return {"message": "Skill added or updated."}


@router.delete("/task/{task_id}/skill/{skill_name}")
def delete_task_skill(task_id: str, skill_name: str, driver: Driver):
    def write(tx):
        require_planning(lock_task(tx, task_id))
        tx.run(
            """
            MATCH (:Task {taskId: $id})-[r:REQUIRES]->(s:Skill)
            WHERE coalesce(s.skill_name, s.skillName) = $name
            DELETE r
            """,
            id=task_id, name=skill_name,
        ).consume()
        invalidate_recommendations(tx, task_id)

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)
    return {"message": "Skill removed."}


@router.post("/task/{task_id}/save_skills_bulk")
def save_task_skills(task_id: str, data: SaveSkillsBulkRequest, driver: Driver):
    skills = [normalize_skill(skill) for skill in data.skills]
    with driver.session(database=DATABASE) as session:
        session.execute_write(replace_task_skills, task_id, skills)
    return {"message": f"Updated {len(skills)} required skills."}


@router.post("/task/{task_id}/chat_analyze")
def chat_analyze(task_id: str, data: ChatAnalyzeRequest, request: Request, driver: Driver):
    with driver.session(database=DATABASE) as session:
        task = get_task_record(session, task_id)
    require_planning(task)
    result = analyze_skills(request.app.state.gemini, task["taskName"], data.message)
    return {
        "reply": result["reply"],
        "skills_suggested": [
            {**skill, "name": skill["skillName"]} for skill in result["skills"]
        ],
    }


@router.get("/task/{task_id}/recommend_teams")
@router.post("/task/{task_id}/recommend_teams")
def recommend_teams(task_id: str, request: Request, driver: Driver):
    data = get_task_requirements_and_candidates(task_id, driver)
    if not data:
        raise HTTPException(404, "Task not found.")
    require_planning(data)
    results = solve_team_optimization_milp(data, team_size=data["team_size"])
    if "error" in results:
        raise HTTPException(422, results["error"])

    with driver.session(database=DATABASE) as session:
        projects = project_costs(session, task_id)

    members = {}
    for candidate in data["candidates"]:
        employee_id = candidate["person_id"]
        members[employee_id] = {
            "employeeId": employee_id,
            "fullName": candidate["person_name"],
            "position": candidate["position"] or "Developer",
            "skillMatch": calculate_final_match_score([employee_id], [candidate], data["requirements"]),
        }
    teams = []
    for key, name, description in STRATEGIES:
        result = results.get(key, {})
        if "team_ids" in result:
            estimate = estimate_cost(result, data["workload_hours"])
            over = [row for row in projects if row["committed"] + estimate > row["budget"]]
            teams.append({
                "teamName": name,
                "teamSize": len(result["team_ids"]),
                "skillMatch": result["match_score"],
                "cost": f"${result['total_cost_per_hour']:,.2f}/hr",
                "estimatedCost": estimate,
                "budgetWarning": over and {
                    "budget": over[0]["budget"], "projected": round(over[0]["committed"] + estimate, 2),
                } or None,
                "description": description,
                "members": [members[person_id] for person_id in result["team_ids"]],
            })

    if request.method == "POST":
        save_recommendations_to_neo4j(task_id, data["workload_hours"], results, driver, data["revision"])
    return teams


@router.post("/task/{task_id}/assign_team")
def handle_assign_team(task_id: str, req: AssignTeamRequest, driver: Driver):
    with driver.session(database=DATABASE) as session:
        session.execute_write(assign_team, task_id, req.employee_ids)
    return {"message": "Team assigned."}


@router.get("/task/{task_id}/replacements/{employee_id}")
def get_replacements(task_id: str, employee_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.execute_read(find_replacements, task_id, employee_id)


@router.post("/task/{task_id}/replace_member")
def handle_replace_member(task_id: str, req: ReplaceMemberRequest, driver: Driver, account=Depends(require_pm)):
    with driver.session(database=DATABASE) as session:
        session.execute_write(replace_member, task_id, req.leavingId, req.joiningId, account["email"])
    return {"message": "Team member replaced."}


@router.post("/task/{task_id}/complete")
def handle_complete_task(task_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.execute_write(complete_task, task_id)


@router.get("/task/{task_id}")
def get_task_by_id(task_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        return get_task_record(session, task_id)


@router.get("/task/{task_id}/details_view")
def get_task_details(task_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        info = get_task_record(session, task_id)
        skills = [skill["skillName"] for skill in info.pop("skills")]
        members = session.run(
            """
            MATCH (p:Person)-[w:WORK_ON|WORKED_ON]->(:Task {taskId: $id})
            RETURN p.personId AS employeeId, p.personName AS fullName,
                   coalesce(p.position, 'Developer') AS position, max(w.skillMatch) AS skillMatch
            ORDER BY fullName, employeeId
            """,
            id=task_id,
        ).data()
    return {"taskInfo": info, "requiredSkills": skills, "assignedTeam": members}


@router.put("/task/{task_id}")
def update_task(task_id: str, task: AddTaskRequest, driver: Driver):
    def write(tx):
        existing = lock_task(tx, task_id)
        if existing.get("status") == "Completed":
            raise HTTPException(409, "A completed task cannot be changed.")
        for start, end in tx.run(
            """
            MATCH (p:Project)-[:CONTAIN_TASK]->(:Task {taskId: $id})
            WHERE p.archivedAt IS NULL RETURN p.pStartDate, p.pEndDate
            """,
            id=task_id,
        ).values():
            check_project_dates(start, end, task.startDate, task.endDate)
        if existing.get("status") not in ASSIGNABLE_STATUSES | {None} and (
            task.teamSize != (existing.get("teamSize") or 1)
        ):
            raise HTTPException(409, "Team size cannot change after assignment.")
        proposed = Schedule(task.startDate, task.endDate, task.workloadHours, task.teamSize)
        validate_schedule_change(tx, existing, proposed)
        tx.run(
            """
            MATCH (t:Task {taskId: $id})
            SET t.taskName = $taskName, t.teamSize = $teamSize, t.workloadHours = $workloadHours,
                t.difficulty = $difficulty, t.tStartDate = $startDate, t.tEndDate = $endDate
            """,
            id=task_id, **task.model_dump(),
        ).consume()
        if (existing.get("status") or "Planning") in ASSIGNABLE_STATUSES:
            invalidate_recommendations(tx, task_id)

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)
    return {"message": "Task updated."}


@router.delete("/task/{task_id}")
def delete_task(task_id: str, driver: Driver):
    with driver.session(database=DATABASE) as session:
        session.execute_write(archive_task, task_id)
    return {"message": "Task archived. Work history was retained."}
