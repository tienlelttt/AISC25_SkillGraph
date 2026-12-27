from fastapi import APIRouter, Depends

from skillgraph.api.auth import PROJECT_MANAGER, Driver, current_account, require_employee, require_pm, require_profile_access
from skillgraph.config import AVAILABILITY, DATABASE
from skillgraph.services.employee_profiles import (
    get_employee_for_api,
    get_history_for_api,
    get_learning_path_for_api,
    get_skills_for_api,
)

employee_router = APIRouter(prefix="/api/v1/employees", dependencies=[Depends(require_profile_access)])
pm_router = APIRouter(prefix="/api", dependencies=[Depends(require_pm)])


@employee_router.get("/{employee_id}")
def get_employee_profile(employee_id: str, driver: Driver):
    return get_employee_for_api(employee_id, driver)


@employee_router.get("/{employee_id}/skills")
def get_employee_skills(employee_id: str, driver: Driver):
    return get_skills_for_api(employee_id, driver)


@employee_router.get("/{employee_id}/project-history")
def get_employee_history(employee_id: str, driver: Driver, account=Depends(current_account)):
    # A project manager only sees work in their own projects.
    manager = account["email"] if account["role"] == PROJECT_MANAGER else None
    return get_history_for_api(employee_id, driver, manager)


@employee_router.get("/{employee_id}/learning-path", dependencies=[Depends(require_employee)])
def get_employee_learning_path(employee_id: str, driver: Driver):
    return get_learning_path_for_api(employee_id, driver)


@pm_router.get("/filters")
def get_filters(driver: Driver):
    with driver.session(database=DATABASE) as session:
        row = session.run(
            """
            CALL () {
                MATCH (s:Skill)
                RETURN collect(DISTINCT coalesce(s.skill_name, s.skillName)) AS skills
            }
            CALL () {
                MATCH (p:Person) WHERE p.deactivatedAt IS NULL
                RETURN collect(DISTINCT p.department) AS departments
            }
            RETURN skills, departments
            """
        ).single()
    return {
        "skills": sorted(row["skills"], key=str.casefold),
        "departments": sorted(row["departments"], key=str.casefold),
        "availability": ["Available", "Unavailable"],
    }


@pm_router.get("/employees")
def get_employees(driver: Driver):
    with driver.session(database=DATABASE) as session:
        return session.run(
            f"""
            MATCH (p:Person) WHERE p.deactivatedAt IS NULL
            {AVAILABILITY}
            OPTIONAL MATCH (p)-[h:HAS_SKILL]->(s:Skill)
            WITH p, s, availability, max(h.levelSkill) AS level
            RETURN p.personId AS personId, p.personName AS personName, p.gmail AS gmail,
                   p.position AS position, p.department AS department, p.certification AS certification,
                   availability AS availabilityPercent, p.experienceYears AS experienceYears, p.competencyLevels AS competencyLevels,
                   [v IN collect({{skill: coalesce(s.skill_name, s.skillName), level: level}})
                      WHERE v.skill IS NOT NULL] AS skillLevels,
                   collect(DISTINCT coalesce(s.skill_name, s.skillName)) AS skills,
                   CASE WHEN availability > 0
                        THEN 'Available' ELSE 'Unavailable' END AS status
            ORDER BY personName, personId
            """
        ).data()
