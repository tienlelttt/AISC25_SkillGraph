
import argparse
import json

from fastapi import HTTPException
from pulp import (
    LpBinary,
    LpMaximize,
    LpMinimize,
    LpProblem,
    LpSolutionOptimal,
    LpVariable,
    PULP_CBC_CMD,
    lpSum,
    value,
)

from skillgraph.config import DATABASE, require_driver
from skillgraph.services.capacity import Schedule, employees_over_capacity

MIN_COST_COVERAGE = 0.60
TOLERANCE = 1e-7
STRATEGIES = ("coverage_team", "cost_effective_team", "balanced_team")


def get_task_requirements_and_candidates(task_id, driver=None, *, tx=None, employee_ids=None, schedule=None):
    if tx is None:
        with driver.session(database=DATABASE) as session:
            return session.execute_read(
                lambda transaction: get_task_requirements_and_candidates(task_id, tx=transaction)
            )

    row = tx.run(
        """
        MATCH (t:Task {taskId: $id})
        WHERE t.archivedAt IS NULL
        OPTIONAL MATCH (t)-[r:REQUIRES]->(s:Skill)
        WITH t, coalesce(s.skill_name, s.skillName) AS name,
             max(coalesce(r.requiredLevel, 3.0)) AS level, max(coalesce(r.priority, 1)) AS priority
        WITH t, collect(CASE WHEN name IS NOT NULL THEN {
            skill_name: name, required_level: level, priority: priority
        } END) AS requirements
        RETURN t.status AS status, coalesce(t.teamSize, 1) AS team_size, t.revision AS revision,
               coalesce(t.workloadHours, 0.0) AS workload_hours,
               t.tStartDate AS start_date, t.tEndDate AS end_date, requirements
        """,
        id=task_id,
    ).single()
    if row is None:
        return None
    data = row.data()
    targets = [item["skill_name"].casefold() for item in data["requirements"] if item["priority"] > 0]
    if not targets:
        return {**data, "candidates": [], "capacity_conflicts": set()}

    people = tx.run(
        """
        MATCH (p:Person)-[h:HAS_SKILL]->(s:Skill)
        WHERE p.personId IS NOT NULL AND p.deactivatedAt IS NULL AND ($ids IS NULL OR p.personId IN $ids)
        OPTIONAL MATCH (s)-[e:IS_EQUIVALENT_TO]->(target:Skill)
        WHERE toLower(coalesce(target.skill_name, target.skillName)) IN $targets
        WITH p, h, s, e, target
        WHERE toLower(coalesce(s.skill_name, s.skillName)) IN $targets OR target IS NOT NULL
        WITH p, collect(DISTINCT {
            skill_name: coalesce(s.skill_name, s.skillName), level: coalesce(toFloat(h.levelSkill), 0)
        }) AS skills,
        collect(DISTINCT CASE WHEN target IS NOT NULL THEN {
            from: coalesce(s.skill_name, s.skillName), to: coalesce(target.skill_name, target.skillName),
            score: coalesce(toFloat(e.equivalenceScore), 0)
        } END) AS equivalent_data
        RETURN p.personId AS person_id, coalesce(p.personName, p.personId) AS person_name,
               p.position AS position, coalesce(toFloat(p.costPerHour), 0) AS cost,
               skills, equivalent_data
        ORDER BY person_id
        """,
        ids=employee_ids,
        targets=targets,
    ).data()
    schedule = schedule or Schedule.from_values(
        data["start_date"], data["end_date"], data["workload_hours"], data["team_size"]
    )
    conflicts = employees_over_capacity(tx, [person["person_id"] for person in people], schedule, task_id)
    return {
        **data,
        "candidates": [person for person in people if person["person_id"] not in conflicts],
        "capacity_conflicts": conflicts,
    }


def effective_levels(person):
    owned = {}
    for skill in person.get("skills", []):
        if skill.get("skill_name"):
            name = skill["skill_name"].casefold()
            owned[name] = max(owned.get(name, 0), float(skill.get("level") or 0))
    levels = owned.copy()
    for item in person.get("equivalent_data", []):
        source, target = item.get("from"), item.get("to")
        if source and target:
            target = target.casefold()
            score = min(1.0, max(0.0, float(item.get("score") or 0)))
            levels[target] = max(levels.get(target, 0), owned.get(source.casefold(), 0) * score)
    return levels


def calculate_effective_level(person_data, skill_name):
    return effective_levels(person_data).get(skill_name.casefold(), 0.0)


def weighted_coverage(candidates, requirements):
    skills = {}
    for item in requirements:
        name = item.get("skill_name")
        level = float(item.get("required_level") or 0)
        priority = float(item.get("priority", 1) or 0)
        if name and level > 0 and priority > 0:
            name = name.casefold()
            old_level, old_priority = skills.get(name, (0, 0))
            skills[name] = (max(old_level, level), max(old_priority, priority))

    total = sum(priority for _, priority in skills.values())
    matrix = {}
    for person in candidates:
        levels = effective_levels(person)
        for index, (name, (level, priority)) in enumerate(skills.items()):
            score = min(levels.get(name, 0), level) / level * priority / total
            if score > 0:
                matrix[person["person_id"], index] = score
    return skills, matrix


def calculate_final_match_score(team_person_ids, candidates, requirements, max_skills_per_person=None):
    team_ids = set(team_person_ids)
    people = [person for person in candidates if person["person_id"] in team_ids]
    skills, matrix = weighted_coverage(people, requirements)
    if not matrix:
        return 0.0
    if max_skills_per_person is not None:
        result = solve_team_optimization_milp(
            {"requirements": requirements, "candidates": people}, len(people),
            max_skills_per_person=max_skills_per_person,
        )
        return result.get("coverage_team", {}).get("match_score", 0.0)

    best_by_skill = [0.0] * len(skills)
    for (_, skill), score in matrix.items():
        best_by_skill[skill] = max(best_by_skill[skill], score)
    return round(sum(best_by_skill) * 100, 2)


def solve_team_optimization_milp(data, team_size=1, alpha=0.6, max_skills_per_person=None):
    if team_size < 1 or not 0 <= alpha <= 1 or (
        max_skills_per_person is not None and max_skills_per_person < 1
    ):
        return {"error": "Invalid team optimization settings."}

    candidates = {person["person_id"]: person for person in data.get("candidates", [])}
    skills, matrix = weighted_coverage(candidates.values(), data.get("requirements", []))
    if not skills:
        return {"error": "Add at least one required skill with a positive priority."}
    if len(candidates) < team_size or not matrix:
        return {key: {"status": "Infeasible"} for key in STRATEGIES}

    people = sorted(candidates)
    costs = {pid: max(0.0, float(candidates[pid].get("cost") or 0)) for pid in people}
    problem = LpProblem("Team_Optimization")
    selected = {pid: LpVariable(f"employee_{index}", cat=LpBinary) for index, pid in enumerate(people)}
    assigned = {edge: LpVariable(f"coverage_{index}", cat=LpBinary) for index, edge in enumerate(matrix)}
    by_person = {pid: [] for pid in people}
    by_skill = [[] for _ in skills]
    problem += lpSum(selected.values()) == team_size
    for (pid, skill), decision in assigned.items():
        by_person[pid].append(decision)
        by_skill[skill].append(decision)
        problem += decision <= selected[pid]
    for decisions in by_skill:
        problem += lpSum(decisions) <= 1
    if max_skills_per_person is not None:
        for pid, decisions in by_person.items():
            problem += lpSum(decisions) <= max_skills_per_person * selected[pid]

    score = lpSum(assigned[edge] * coefficient for edge, coefficient in matrix.items())
    cost = lpSum(selected[pid] * costs[pid] for pid in people)
    solver = PULP_CBC_CMD(msg=False, timeLimit=10, gapRel=0)
    results = {}

    def solve(objective, sense):
        problem.sense = sense
        problem.setObjective(objective)
        problem.solve(solver)
        return problem.sol_status == LpSolutionOptimal

    def snapshot():
        ids = [pid for pid in people if (selected[pid].varValue or 0) > 0.5]
        raw_score = max(0.0, min(1.0, float(value(score) or 0)))
        raw_cost = sum(costs[pid] for pid in ids)
        return {
            "status": "Optimal",
            "team_ids": ids,
            "match_score": round(raw_score * 100, 2),
            "total_cost_per_hour": round(raw_cost, 2),
        }, raw_score, raw_cost

    if not solve(score, LpMaximize):
        raise HTTPException(503, "The optimizer did not finish. Reduce the candidate pool or try again.")

    coverage, max_score, max_cost = snapshot()
    problem += score >= max_score - TOLERANCE, "best_score"
    if solve(cost, LpMinimize):
        coverage, _, max_cost = snapshot()
    del problem.constraints["best_score"]
    results["coverage_team"] = coverage

    if max_score + TOLERANCE >= MIN_COST_COVERAGE:
        problem += score >= MIN_COST_COVERAGE - TOLERANCE, "minimum_score"
        if solve(cost, LpMinimize):
            cheapest, _, min_cost = snapshot()
            problem += cost <= min_cost + TOLERANCE, "best_cost"
            if solve(score, LpMaximize):
                cheapest, _, _ = snapshot()
            del problem.constraints["best_cost"]
            results["cost_effective_team"] = cheapest
        else:
            raise HTTPException(503, "The optimizer could not finish comparing team costs.")
        min_score = MIN_COST_COVERAGE
    else:
        results["cost_effective_team"] = {"status": "Infeasible"}
        min_cost = sum(sorted(costs.values())[:team_size])
        min_score = 0.0

    cost_span = max_cost - min_cost
    score_span = max_score - min_score
    if cost_span <= TOLERANCE:
        results["balanced_team"] = coverage.copy()
    elif score_span <= TOLERANCE or alpha == 0:
        if "team_ids" in results["cost_effective_team"]:
            results["balanced_team"] = results["cost_effective_team"].copy()
        elif solve(cost, LpMinimize):
            results["balanced_team"], _, _ = snapshot()
        else:
            results["balanced_team"] = {"status": "Unavailable"}
    else:
        problem += cost <= max_cost + TOLERANCE, "coverage_cost"
        objective = alpha * (score - min_score) / score_span + (1 - alpha) * (max_cost - cost) / cost_span
        if solve(objective, LpMaximize):
            results["balanced_team"], _, _ = snapshot()
        else:
            results["balanced_team"] = {"status": "Unavailable"}
    return results


def estimate_cost(team, workload_hours):
    return round(team["total_cost_per_hour"] * workload_hours / len(team["team_ids"]), 2)


def save_recommendations_to_neo4j(task_id, workload_hours, results, driver, revision):
    recommendations = []
    for key in STRATEGIES:
        result = results.get(key, {})
        if "team_ids" in result:
            recommendations.append({
                **result,
                "strategy": key.removesuffix("_team"),
                "total_cost_estimate": estimate_cost(result, workload_hours),
            })

    def write(tx):
        from skillgraph.services.task_service import lock_task, require_planning

        task = lock_task(tx, task_id)
        require_planning(task)
        if task.get("revision") != revision:
            raise HTTPException(409, "Task requirements changed. Run the optimizer again.")
        tx.run(
            """
            MATCH (:Task {taskId: $id})-[:HAS_RECOMMENDATION]->(r:Recommendation)
            DETACH DELETE r
            """,
            id=task_id,
        ).consume()
        tx.run(
            """
            MATCH (t:Task {taskId: $id})
            UNWIND $items AS item
            CREATE (t)-[:HAS_RECOMMENDATION]->(r:Recommendation {
                strategy: item.strategy, match_score: item.match_score,
                total_cost_per_hour: item.total_cost_per_hour,
                total_cost_estimate: item.total_cost_estimate, status: 'pending'
            })
            WITH r, item
            UNWIND item.team_ids AS id
            MATCH (p:Person {personId: id})
            CREATE (r)-[:INCLUDES_PERSON]->(p)
            """,
            id=task_id, items=recommendations,
        ).consume()

    with driver.session(database=DATABASE) as session:
        session.execute_write(write)


def main():
    parser = argparse.ArgumentParser(description="Recommend teams for a project's planning tasks.")
    parser.add_argument("project_id")
    args = parser.parse_args()
    with require_driver() as driver, driver.session(database=DATABASE) as session:
        task_ids = session.run(
            """
            MATCH (p:Project {projectId: $id})-[:CONTAIN_TASK]->(t:Task)
            WHERE p.archivedAt IS NULL AND t.archivedAt IS NULL
              AND coalesce(t.status, 'Planning') IN ['Planning', 'Pending']
            RETURN t.taskId ORDER BY t.taskId
            """,
            id=args.project_id,
        ).value()
        for task_id in task_ids:
            data = get_task_requirements_and_candidates(task_id, driver)
            results = solve_team_optimization_milp(data, data["team_size"])
            if "error" not in results:
                save_recommendations_to_neo4j(task_id, data["workload_hours"], results, driver, data["revision"])
            print(json.dumps({"taskId": task_id, **results}, ensure_ascii=False))


if __name__ == "__main__":
    main()
