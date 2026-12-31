
import csv
import os
import secrets
from datetime import date, timedelta
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from skillgraph.config import DATABASE, ROOT, create_driver
from skillgraph.application import app
from skillgraph.api import auth
from skillgraph.services.capacity import Schedule, fits_capacity
from skillgraph.services.course_catalog import COURSES, get_courses_for_gaps
from skillgraph.services.skill_analysis import ONTOLOGY, analyze_skills
from skillgraph.tools.database_admin import assign_unmanaged_projects, create_schema, import_employees, save_account
from skillgraph.services.team_optimizer import calculate_final_match_score, solve_team_optimization_milp


@pytest.fixture
def offline_client(monkeypatch):
    monkeypatch.setenv("NEO4J_PASSWORD", "")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    with TestClient(app) as client:
        yield client


@pytest.fixture
def graph_clients(monkeypatch):
    uri = os.getenv("SKILLGRAPH_TEST_NEO4J_URI")
    password = os.getenv("SKILLGRAPH_TEST_NEO4J_PASSWORD")
    if not uri or not password:
        pytest.skip("Set SKILLGRAPH_TEST_NEO4J_URI and SKILLGRAPH_TEST_NEO4J_PASSWORD to use a seeded test server.")
    monkeypatch.setenv("NEO4J_URI", uri)
    monkeypatch.setenv("NEO4J_PASSWORD", password)
    monkeypatch.setenv("NEO4J_USER", "neo4j")
    monkeypatch.setenv("GEMINI_API_KEY", "")

    pm_email = f"test-{secrets.token_hex(5)}@skillgraph.test"
    pm_password = secrets.token_urlsafe(24)
    employee_password = secrets.token_urlsafe(24)
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        create_schema(session)
        person = session.run(
            """
            MATCH (p:Person)-[:HAS_SKILL]->(s:Skill)
            WHERE p.gmail IS NOT NULL
            RETURN p.personId AS id, p.gmail AS email, s.skill_name AS skill
            ORDER BY p.personId, s.skill_name LIMIT 1
            """
        ).single()
        assert person, "The disposable database must contain the seeded sample data."
        save_account(session, pm_email, pm_password, "Test PM")
        save_account(session, person["email"], employee_password, None, person["id"])

    with TestClient(app) as pm, TestClient(app) as employee:
        assert pm.post("/api/v1/login", json={"email": pm_email, "password": "incorrect"}).status_code == 401
        for client, email, password in (
            (pm, pm_email, pm_password), (employee, person["email"], employee_password)
        ):
            response = client.post("/api/v1/login", json={"email": email, "password": password})
            assert response.status_code == 200, response.text
            assert "HttpOnly" in response.headers["set-cookie"]
        yield pm, employee, person


def test_login_pages_work_without_database(offline_client):
    for path in ("/", "/login"):
        response = offline_client.get(path)
        assert response.status_code == 200
        assert "SkillGraph" in response.text
    assert offline_client.get("/health").status_code == 503


def test_old_page_addresses_still_open(offline_client):
    for old, new in (("login", "/login"), ("admin", "/admin"), ("pm-dashboard", "/pm"), ("index", "/employee")):
        response = offline_client.get(f"/{old}.html", follow_redirects=False)
        assert (response.status_code, response.headers["location"]) == (303, new)
    assert offline_client.get("/unknown.html").status_code == 404


def test_pages_can_notice_an_update(offline_client):
    style = offline_client.get("/static/common/ui.css")
    assert style.headers["cache-control"] == "no-cache"
    assert style.headers["x-app-version"] == offline_client.get("/health").headers["x-app-version"]


def test_anonymous_access_requires_a_session(offline_client):
    assert offline_client.get("/api/projects").status_code == 401
    assert offline_client.get("/api/v1/employees/E0001").status_code == 401
    page = offline_client.get("/pm", follow_redirects=False)
    assert page.status_code == 303
    assert page.headers["location"] == "/login"
    # Without a database nobody can be recognised, so the sign-in page explains why.
    offline_client.cookies.set(auth.COOKIE_NAME, "x" * 43)
    page = offline_client.get("/pm", follow_redirects=False)
    assert page.headers["location"] == "/login?reason=unavailable"
    offline_client.cookies.set(auth.COOKIE_NAME, "too-short")
    page = offline_client.get("/pm", follow_redirects=False)
    assert page.headers["location"] == "/login?reason=expired"
    offline_client.cookies.clear()
    response = offline_client.post(
        "/api/v1/login", json={"email": "pm@skillgraph.vn", "password": "invalid"}
    )
    assert response.status_code == 503


def test_login_attempts_reset_after_the_window(monkeypatch):
    now = [0]
    monkeypatch.setattr(auth, "LOGIN_ATTEMPTS", {})
    monkeypatch.setattr(auth, "monotonic", lambda: now[0])
    for _ in range(auth.LOGIN_LIMIT):
        auth.count_login_attempt(("a@example.test", "1"))
    with pytest.raises(HTTPException) as caught:
        auth.count_login_attempt(("a@example.test", "1"))
    assert caught.value.status_code == 429
    auth.count_login_attempt(("a@example.test", "2"))
    now[0] = auth.LOGIN_WINDOW
    auth.count_login_attempt(("a@example.test", "1"))


def test_repeated_wrong_passwords_are_blocked(graph_clients):
    email = f"locked-{secrets.token_hex(4)}@example.test"
    password = secrets.token_urlsafe(24)
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        save_account(session, email, password, "Locked PM")
    with TestClient(app) as client:
        def sign_in(value):
            return client.post("/api/v1/login", json={"email": email, "password": value})
        assert sign_in(password).status_code == 200
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = [response.status_code for response in pool.map(sign_in, ["wrong"] * 8)]
        assert sorted(codes) == [401] * 5 + [429] * 3
        blocked = sign_in(password)
        assert blocked.status_code == 429
        assert int(blocked.headers["retry-after"]) > 0


def test_optimizer_uses_consistent_scores_and_priorities():
    requirements = [
        {"skill_name": "Java", "required_level": 4, "priority": 3},
        {"skill_name": "Python", "required_level": 5, "priority": 0},
    ]
    candidates = [
        {"person_id": "best", "cost": 20, "skills": [{"skill_name": "Java", "level": 4}]},
        {"person_id": "cheap", "cost": 10, "skills": [{"skill_name": "java", "level": 3}]},
    ]
    results = solve_team_optimization_milp({"candidates": candidates, "requirements": requirements})
    assert results["coverage_team"]["team_ids"] == ["best"]
    assert results["cost_effective_team"]["team_ids"] == ["cheap"]
    assert results["cost_effective_team"]["match_score"] == 75
    for result in results.values():
        assert result["match_score"] == calculate_final_match_score(result["team_ids"], candidates, requirements)


def test_optimizer_scores_capacity_constrained_coverage():
    requirements = [
        {"skill_name": name, "required_level": 5, "priority": 3} for name in ("Java", "Python")
    ]
    candidates = [
        {"person_id": "both", "cost": 20, "skills": [
            {"skill_name": "Java", "level": 5}, {"skill_name": "Python", "level": 5}
        ]},
        {"person_id": "only-one", "cost": 10, "skills": [{"skill_name": "Java", "level": 4}]},
    ]
    data = {"candidates": candidates, "requirements": requirements}
    result = solve_team_optimization_milp(data, 2, max_skills_per_person=1)
    assert result["coverage_team"]["match_score"] == 90
    assert calculate_final_match_score(["both", "only-one"], candidates, requirements, 1) == 90


def test_project_team_and_employee_history(graph_clients):
    pm, employee, person = graph_clients
    assert pm.get("/health").status_code == 200
    assert employee.get("/api/projects").status_code == 403
    assert employee.get("/api/v1/employees/another").status_code == 403
    assert employee.get(f"/api/v1/employees/{person['id']}/learning-path").status_code == 200
    assert pm.get("/api/filters").status_code == 200
    assert any(row["availabilityPercent"] > 0 for row in pm.get("/api/employees").json())

    project = {
        "projectName": f"QA Project {secrets.token_hex(4)}", "clientName": "Test Client", "projectDesc": "Test",
        "domain": "Test", "startDate": "2025-01-01", "endDate": "2025-01-31",
        "tasks": [{
            "taskName": "QA Task", "teamSize": 1, "workloadHours": 1,
            "difficulty": "Hard", "taskStartDate": "2025-01-01", "taskEndDate": "2025-01-31",
        }],
    }
    invalid = {**project, "tasks": [{**project["tasks"][0], "taskEndDate": "2024-12-31"}]}
    assert pm.post("/api/createProject", json=invalid).status_code == 422
    created = pm.post("/api/createProject", json=project)
    assert created.status_code == 200, created.text
    pid = created.json()["projectId"]
    tid = pm.get(f"/api/project/{pid}/tasks").json()[0]["taskId"]
    assert pm.get(f"/api/task/{tid}").json()["difficulty"] == "Hard"
    base = f"/api/task/{tid}"
    save = pm.post(base + "/save_skills_bulk", json={
        "skills": [{"skillName": person["skill"], "priority": 3, "requiredLevel": 2}],
    })
    assert save.status_code == 200, save.text
    assert pm.post(base + "/chat_analyze", json={"taskName": "QA Task", "message": "Write code"}).status_code == 503
    recommended = pm.post(base + "/recommend_teams")
    assert recommended.status_code == 200, recommended.text
    assert recommended.json()[0]["teamSize"] == 1
    assignment = pm.post(base + "/assign_team", json={"employee_ids": [person["id"]]})
    assert assignment.status_code == 200, assignment.text
    assert pm.post(base + "/assign_team", json={"employee_ids": [person["id"]]}).status_code == 200
    details = pm.get(base + "/details_view").json()
    assert details["assignedTeam"][0]["skillMatch"] > 0

    def current_level():
        skills = employee.get(f"/api/v1/employees/{person['id']}/skills").json()
        return next(skill["score"] for skill in skills if skill["skill_name"] == person["skill"])

    before = current_level()
    with ThreadPoolExecutor(max_workers=2) as pool:
        completions = list(pool.map(lambda _: pm.post(base + "/complete"), range(2)))
    assert [response.status_code for response in completions] == [200, 200], [
        response.text for response in completions
    ]
    assert current_level() == pytest.approx(min(5, before + 0.3))
    history = employee.get(f"/api/v1/employees/{person['id']}/project-history").json()
    tasks = [task for item in history for task in item["tasksDone"] if task["taskId"] == tid]
    assert len(tasks) == 1
    assert tasks[0]["status"] == "Completed"
    if before < 5:
        assert "Gains:" in tasks[0]["feedback"]
    assert pm.delete(f"/api/project/{pid}").status_code == 200
    assert pm.get(base).status_code == 404


def test_evidence_download_and_single_approval(graph_clients):
    pm, employee, person = graph_clients
    content = b"%PDF-1.4\n%%EOF"
    sent = employee.post(
        "/api/request-certification",
        data={"certName": f"Test certificate {secrets.token_hex(4)}"},
        files={"evidence": ("test.pdf", content, "application/pdf")},
    )
    assert sent.status_code == 200, sent.text
    rid = sent.json()["requestId"]
    assert employee.get(f"/api/requests/{rid}/evidence").status_code == 403
    assert pm.get(f"/api/requests/{rid}/evidence").content == content
    decision = {"requestId": rid, "action": "Approve", "points": 0.5, "targetSkill": person["skill"]}
    for _ in range(2):
        approved = pm.post("/api/process-request", json=decision)
        assert approved.status_code == 200, approved.text
    assert rid not in {row["requestId"] for row in pm.get("/api/pending-requests").json()}
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        session.run(
            """
            MATCH (p:Person {personId: $id}) UNWIND range(1, 50) AS days
            CREATE (p)-[:HAS_NOTIF]->(:Notification {message: 'Older', date: datetime() - duration({days: days})})
            """,
            id=person["id"],
        ).consume()
    endpoint = f"/api/notifications/{person['id']}"
    # Counting does not mark anything as read. Opening the list does.
    unread = [employee.get(endpoint + "/unread").json()["unread"] for _ in range(2)]
    assert unread[0] == unread[1] >= 51
    assert employee.get("/api/notifications/someone-else/unread").status_code == 403
    first, second = (employee.post(endpoint).json() for _ in range(2))
    assert employee.get(endpoint + "/unread").json() == {"unread": 0}
    assert len(first) == 50
    assert first[0]["unread"] is True
    assert "Test certificate" in first[0]["message"]
    assert second == [{**item, "unread": False} for item in first]
    assert employee.post("/api/v1/logout").status_code == 204
    assert employee.get("/api/v1/session").status_code == 401



def test_capacity_uses_peak_overlap_and_divides_work_by_team():
    start = date(2027, 1, 1)
    end = date(2027, 1, 7)
    proposal = Schedule(start, end, 20, 2)
    first = Schedule(date(2027, 1, 1), date(2027, 1, 4), 12, 1)
    second = Schedule(date(2027, 1, 5), date(2027, 1, 7), 18, 1)
    overlapping = Schedule(date(2027, 1, 4), date(2027, 1, 4), 1, 1)
    assert fits_capacity(proposal, [first, second], 40)
    assert not fits_capacity(proposal, [first, second, overlapping], 40)
    assert not fits_capacity(proposal, [first], 40, 50)
    assert fits_capacity(Schedule(start, end, 80, 2), [], 40)


def test_capacity_counts_working_days():
    def book(first, last, hours):
        return Schedule(date(2027, 1, first), date(2027, 1, last), hours, 1)

    week = book(4, 8, 40)
    assert fits_capacity(week, [], 40)
    assert not fits_capacity(book(4, 8, 41), [], 40)
    assert fits_capacity(book(4, 4, 8), [], 40)
    assert fits_capacity(book(4, 10, 40), [], 40)
    # A shared weekend does not make two full weeks collide.
    assert fits_capacity(book(9, 15, 40), [book(4, 10, 40)], 40)
    assert not fits_capacity(book(8, 15, 48), [week], 40)
    # Weekend-only work is still limited by one working day of capacity.
    assert fits_capacity(book(9, 10, 16), [week], 40)
    assert not fits_capacity(book(9, 9, 1), [book(9, 10, 16)], 40)


def test_remaining_schedule_keeps_the_daily_load():
    week = Schedule(date(2027, 1, 4), date(2027, 1, 8), 40, 1)
    assert week.remaining(date(2027, 1, 1)) == week
    rest = week.remaining(date(2027, 1, 7))
    assert (rest.start, rest.hours, rest.hours_per_person_day) == (date(2027, 1, 7), 16, 8)
    assert week.remaining(date(2027, 1, 9)) is None


def test_displayed_availability_matches_assignment_rule(graph_clients):
    pm, _, person = graph_clients
    start = date.today() - timedelta(days=3)
    end = date.today() + timedelta(days=9)

    def availability():
        rows = pm.get("/api/employees").json()
        return next(row["availabilityPercent"] for row in rows if row["personId"] == person["id"])

    before = availability()
    project = create_test_project(pm, start.isoformat(), end.isoformat())
    _, task = add_test_task(pm, project, person["skill"], start=start.isoformat(), end=end.isoformat(), hours=9)
    assert pm.post(task + "/assign_team", json={"employee_ids": [person["id"]]}).status_code == 200
    expected = 100 * Schedule(start, end, 9, 1).hours_per_person_day / 8
    assert before - availability() == pytest.approx(expected, abs=0.02)
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_all_course_records_have_clear_https_destinations():
    gaps = [
        {"skillName": skill.upper(), "currentLevel": 0, "requiredLevel": 5, "gapType": "mandatory"}
        for skill in COURSES
    ]
    courses = get_courses_for_gaps(gaps)
    assert sum(len(items) for items in courses.values()) == sum(
        len(items) for levels in COURSES.values() for items in levels.values()
    ) == 230
    assert all(course["url"].startswith("https://") for items in courses.values() for course in items)
    assert {course["linkKind"] for course in courses["internal"]} == {"resource"}
    assert {course["linkKind"] for course in courses["external"]} >= {"course", "catalog", "search"}


def test_ontology_covers_sample_skills_and_courses():
    with (ROOT / "data" / "sample" / "skills.csv").open(encoding="utf-8-sig", newline="") as source:
        skills = {row["skill_name"] for row in csv.DictReader(source)}
    names = {row["skill_name"] for row in ONTOLOGY.values()}
    assert skills <= names
    assert {skill.casefold() for skill in COURSES} <= ONTOLOGY.keys()


def test_gemini_normalizes_ontology_matches():
    def respond(**kwargs):
        assert "Python" in kwargs["contents"]
        return SimpleNamespace(text=(
            '{"reply":"Python","skills":['
            '{"skillName":"python","level":3,"priority":2},'
            '{"skillName":"Python","level":4,"priority":3},'
            '{"skillName":"Unlisted QA Skill","level":2,"priority":1}]}'
        ))
    fake = SimpleNamespace(models=SimpleNamespace(generate_content=respond))
    result = analyze_skills(fake, "Python service", "Build with Python")
    assert [item["skillName"] for item in result["skills"]] == ["Python"]


@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError])
def test_gemini_network_failures_offer_manual_entry(failure):
    def respond(**kwargs):
        raise failure("offline")
    fake = SimpleNamespace(models=SimpleNamespace(generate_content=respond))
    with pytest.raises(HTTPException) as caught:
        analyze_skills(fake, "Task", "Description")
    assert caught.value.status_code == 502
    assert "manually" in caught.value.detail


def create_test_project(pm, start="2027-01-01", end="2027-01-31", budget=0):
    response = pm.post("/api/createProject", json={
        "projectName": f"Regression {secrets.token_hex(4)}", "clientName": "Test",
        "projectDesc": "Capacity and archival tests",
        "startDate": start, "endDate": end, "budget": budget,
    })
    assert response.status_code == 200, response.text
    return response.json()["projectId"]


def add_test_task(pm, project, skill, *, start="2027-01-01", end="2027-01-07", hours=1):
    response = pm.post(f"/api/project/{project}/addTask", json={
        "taskName": "Regression task", "teamSize": 1, "workloadHours": hours,
        "difficulty": "Hard", "startDate": start, "endDate": end,
    })
    assert response.status_code == 200, response.text
    task_id = response.json()["taskId"]
    resource = f"/api/task/{task_id}"
    result = pm.post(resource + "/save_skills_bulk", json={
        "skills": [{"skillName": skill, "priority": 3, "requiredLevel": 2}],
    })
    assert result.status_code == 200, result.text
    return task_id, resource


def test_assignment_capacity_checks_recommendations_writes_and_schedule_edits(graph_clients):
    pm, _, employee = graph_clients
    project = create_test_project(pm)
    members = {"employee_ids": [employee["id"]]}
    _, assigned = add_test_task(pm, project, employee["skill"], hours=35)
    _, overlapping = add_test_task(pm, project, employee["skill"], hours=7)
    _, non_overlapping = add_test_task(
        pm, project, employee["skill"], start="2027-01-08", end="2027-01-14", hours=7
    )
    _, excessive = add_test_task(
        pm, project, employee["skill"], start="2027-01-15", end="2027-01-15", hours=1000
    )
    assert pm.post(assigned + "/assign_team", json=members).status_code == 200
    rejected = pm.post(overlapping + "/assign_team", json=members)
    assert rejected.status_code == 409
    assert "capacity" in rejected.json()["message"]
    recommendations = pm.post(overlapping + "/recommend_teams").json()
    assert all(member["employeeId"] != employee["id"] for team in recommendations for member in team["members"])
    assert pm.post(excessive + "/recommend_teams").json() == []
    assert pm.post(excessive + "/assign_team", json=members).status_code == 409
    assert pm.post(non_overlapping + "/assign_team", json=members).status_code == 200
    move = pm.put(non_overlapping, json={
        "taskName": "Move into an occupied week", "teamSize": 1, "workloadHours": 7,
        "difficulty": "Hard", "startDate": "2027-01-01", "endDate": "2027-01-07",
    })
    assert move.status_code == 409, move.text
    assert pm.get(non_overlapping).json()["startDate"] == "2027-01-08"
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_skill_names_ignore_letter_case(graph_clients):
    pm, employee, person = graph_clients
    name = f"Case Skill {secrets.token_hex(4)}"
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        session.run(
            "MATCH (p:Person {personId: $id}) CREATE (p)-[:HAS_SKILL {levelSkill: 3.0}]->(:Skill {skill_name: $name})",
            id=person["id"], name=name,
        ).consume()
    project = create_test_project(pm)
    _, task = add_test_task(pm, project, name.lower())
    assert [skill["skillName"] for skill in pm.get(task + "/skills").json()] == [name]
    assert pm.post(task + "/assign_team", json={"employee_ids": [person["id"]]}).status_code == 200
    assert pm.post(task + "/complete").status_code == 200
    skills = employee.get(f"/api/v1/employees/{person['id']}/skills").json()
    assert [skill["score"] for skill in skills if skill["skill_name"].lower() == name.lower()] == [pytest.approx(3.3)]
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_overlapping_assignments_use_capacity_atomically(graph_clients):
    pm, _, employee = graph_clients
    project = create_test_project(pm)
    tasks = [
        add_test_task(pm, project, employee["skill"], hours=28)[1] for _ in range(2)
    ]
    members = {"employee_ids": [employee["id"]]}
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda task: pm.post(task + "/assign_team", json=members), tasks))
    assert sorted(response.status_code for response in results) == [200, 409]
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_skill_cap_and_history_survive_archiving(graph_clients):
    pm, employee, person = graph_clients
    profile = f"/api/v1/employees/{person['id']}"
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        session.run(
            """
            MATCH (:Person {personId: $id})-[h:HAS_SKILL]->(:Skill {skill_name: $skill})
            SET h.levelSkill = 4.95
            """,
            id=person["id"], skill=person["skill"],
        ).consume()

    project = create_test_project(pm)
    task_id, task = add_test_task(pm, project, person["skill"])
    assert pm.post(task + "/assign_team", json={"employee_ids": [person["id"]]}).status_code == 200
    for _ in range(2):
        assert pm.post(task + "/complete").status_code == 200
    rating = next(item for item in employee.get(profile + "/skills").json() if item["skill_name"] == person["skill"])
    assert rating["score"] == 5
    assert rating["trend"] == 0.05

    evidence = employee.post(
        "/api/request-certification", data={"certName": "Regression Certificate"},
        files={"evidence": ("qa.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
    )
    assert evidence.status_code == 200, evidence.text
    request_id = evidence.json()["requestId"]
    approved = pm.post("/api/process-request", json={
        "requestId": request_id, "action": "Approve", "points": 0.5, "targetSkill": person["skill"],
    })
    assert approved.status_code == 200, approved.text
    rating = next(item for item in employee.get(profile + "/skills").json() if item["skill_name"] == person["skill"])
    assert rating["score"] == 5
    assert rating["trend"] == 0
    assert "được cộng" not in employee.post(f"/api/notifications/{person['id']}").json()[0]["message"]

    assert pm.delete(task).status_code == 200
    assert pm.get(task).status_code == 404
    assert pm.get(f"/api/project/{project}/tasks").json() == []
    assert pm.delete(f"/api/project/{project}").status_code == 200
    entries = [
        item for item in employee.get(profile + "/project-history").json()
        for item in item["tasksDone"] if item["taskId"] == task_id
    ]
    assert len(entries) == 1
    assert entries[0]["status"] == "Completed"
    assert entries[0]["archived"] is True
    assert "(+0.05)" in entries[0]["feedback"]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as target:
        writer = csv.DictWriter(target, rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_employee_import_rejects_invalid_rows(tmp_path):
    valid = {"personId": "E1", "personName": "An", "gmail": "an@example.test", "costPerHour": 20}
    for rows, message in (
        ([{**valid, "gmail": "an"}], "record 1: gmail"),
        ([{**valid, "costPerHour": ""}], "record 1: costPerHour"),
        ([{**valid, "salary": 1}], "record 1: salary"),
        ([valid, valid], "record 2: duplicate personId"),
    ):
        with pytest.raises(ValueError, match=message):
            import_employees(None, write_csv(tmp_path / "people.csv", rows))

    # A file without records stops the import before the skill ratings are saved.
    empty = tmp_path / "empty.csv"
    empty.write_text(",".join(valid), encoding="utf-8")
    skills = write_csv(tmp_path / "skills.csv", [{"personId": "E1", "skill_name": "Python", "levelSkill": 3}])
    with pytest.raises(ValueError, match="no records"):
        import_employees(None, empty, skills)


def test_employee_import_keeps_scores_and_certificates(graph_clients, tmp_path):
    pm, _, person = graph_clients
    pid = f"QA-{secrets.token_hex(4)}"
    row = {
        "personId": pid, "personName": "Nhân viên mới", "gmail": f"{pid}@example.test".lower(), "costPerHour": 20,
        "position": "Developer", "department": "QA", "certification": "Cert A", "capacity": 40,
    }
    people = write_csv(tmp_path / "people.csv", [row])
    skills = write_csv(tmp_path / "skills.csv", [
        {"personId": pid, "skill_name": person["skill"].upper(), "levelSkill": 3}
    ])
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        assert import_employees(session, people, skills) == (1, 1, [])
        save_account(session, row["gmail"], secrets.token_urlsafe(24), None, pid)
        session.run(
            "MATCH (p:Person {personId: $id})-[h:HAS_SKILL]->() SET h.levelSkill = 3.5, p.certification = 'Cert A, Cert B'",
            id=pid,
        ).consume()
        write_csv(people, [{**row, "costPerHour": 30, "department": ""}])
        import_employees(session, people, skills)
        clash = write_csv(tmp_path / "clash.csv", [{**row, "personId": pid + "-2"}])
        with pytest.raises(ValueError, match="More than one employee"):
            import_employees(session, clash)
        write_csv(skills, [{"personId": "missing", "skill_name": "Python", "levelSkill": 3}])
        with pytest.raises(ValueError, match="unknown employees"):
            import_employees(session, people, skills)
        cost = session.run("MATCH (p:Person {personId: $id}) RETURN p.costPerHour", id=pid).single().value()
    assert cost == 30
    employees = {item["personId"]: item for item in pm.get("/api/employees").json()}
    assert pid + "-2" not in employees
    assert employees[pid]["department"] == "QA"
    assert employees[pid]["certification"] == "Cert A, Cert B"
    assert employees[pid]["skillLevels"] == [{"skill": person["skill"], "level": 3.5}]


def sign_in(client, email, password):
    # A second "with TestClient(app)" would close the shared driver on exit, so extra clients skip it.
    return client.post("/api/v1/login", json={"email": email, "password": password})


@pytest.fixture
def admin_client(graph_clients):
    email, password = f"admin-{secrets.token_hex(5)}@skillgraph.test", secrets.token_urlsafe(24)
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        save_account(session, email, password, "Test Admin", role="Admin")
    admin = TestClient(app)
    assert sign_in(admin, email, password).status_code == 200
    return admin


def add_test_employee(admin, skill, **changes):
    employee = {
        "personId": f"QA-{secrets.token_hex(4)}", "personName": "Test Employee", "costPerHour": 10,
        "position": "Developer", "capacity": 40, **changes,
    }
    employee.setdefault("gmail", f"{employee['personId']}@example.test".lower())
    created = admin.post("/api/admin/employees", json=employee)
    assert created.status_code == 200, created.text
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        session.run(
            """
            MATCH (p:Person {personId: $id}), (s:Skill {skill_name: $skill})
            MERGE (p)-[:HAS_SKILL {levelSkill: 3}]->(s)
            """,
            id=employee["personId"], skill=skill,
        ).consume()
    return employee


def test_projects_belong_to_one_manager(graph_clients, admin_client):
    pm, employee, person = graph_clients
    admin = admin_client
    project = create_test_project(pm)
    _, task = add_test_task(pm, project, person["skill"])
    email, password = f"other-{secrets.token_hex(5)}@skillgraph.test", secrets.token_urlsafe(24)
    account = {"email": email, "password": password, "role": "Project Manager", "displayName": "Other PM"}
    assert admin.post("/api/admin/accounts", json=account).status_code == 200
    assert admin.post("/api/admin/accounts", json=account).status_code == 422

    other = TestClient(app)
    assert sign_in(other, email, password).status_code == 200
    for client in (pm, employee):
        assert client.get("/api/admin/projects").status_code == 403
        assert client.get("/admin", follow_redirects=False).status_code == 303
    assert admin.get("/admin").status_code == 200
    assert admin.get("/api/projects").status_code == 403

    def denied(client):
        edit = {"taskName": "x", "startDate": "2027-01-01", "endDate": "2027-01-02"}
        return {response.status_code for response in (
            client.get(f"/api/project/{project}/tasks"), client.post(f"/api/project/{project}/addTask", json=edit),
            client.delete(f"/api/project/{project}"), client.get(task), client.put(task, json=edit),
            client.get(task + "/details_view"), client.post(task + "/recommend_teams"),
            client.post(task + "/assign_team", json={"employee_ids": [person["id"]]}),
            client.post(task + "/complete"), client.delete(task),
        )}

    assert denied(other) == {404}
    assert project not in {row["projectId"] for row in other.get("/api/projects").json()}

    # A project manager does not learn what the employee does in other projects.
    assert pm.post(task + "/assign_team", json={"employee_ids": [person["id"]]}).status_code == 200
    history = f"/api/v1/employees/{person['id']}/project-history"
    assert pm.get(history).json() and not other.get(history).json()

    def overview():
        return next(row for row in admin.get("/api/admin/projects").json() if row["projectId"] == project)

    assert overview()["managerName"] == "Test PM"
    assert [(row["personId"], row["working"]) for row in overview()["members"]] == [(person["id"], True)]
    moved = admin.put(f"/api/admin/projects/{project}/manager", json={"email": email})
    assert moved.status_code == 200, moved.text
    assert overview()["managerEmail"] == email
    assert denied(pm) == {404}
    assert other.delete(f"/api/project/{project}").status_code == 200


def test_admin_manages_employees_and_accounts(graph_clients, admin_client):
    pm, _, person = graph_clients
    admin = admin_client
    employee = add_test_employee(admin, person["skill"])
    pid, path = employee["personId"], f"/api/admin/employees/{employee['personId']}"
    assert admin.post("/api/admin/employees", json=employee).status_code == 409
    password = secrets.token_urlsafe(24)
    account = {"email": employee["gmail"], "password": password, "role": "Employee", "personId": pid}
    assert admin.post("/api/admin/accounts", json={**account, "email": "wrong@example.test"}).status_code == 422
    assert admin.post("/api/admin/accounts", json=account).status_code == 200

    # The sign-in email follows the profile, and an empty field is cleared.
    email = "new-" + employee["gmail"]
    changed = {"personName": "Renamed", "gmail": email, "costPerHour": 12, "position": None}
    assert admin.put(path, json=changed).status_code == 200
    row = next(item for item in admin.get("/api/admin/employees").json() if item["personId"] == pid)
    assert (row["personName"], row["position"], row["capacity"], row["hasAccount"]) == ("Renamed", None, 40, True)

    worker = TestClient(app)
    assert sign_in(worker, email, password).status_code == 200
    lock = {"email": email, "locked": True}
    assert admin.put("/api/admin/accounts/status", json=lock).status_code == 200
    assert worker.get("/api/v1/session").status_code == 401
    assert sign_in(worker, email, password).status_code == 401
    assert admin.put("/api/admin/accounts/status", json={**lock, "locked": False}).status_code == 200
    password = secrets.token_urlsafe(24)
    assert admin.put("/api/admin/accounts/password", json={"email": email, "password": password}).status_code == 200
    assert sign_in(worker, email, password).status_code == 200

    project = create_test_project(pm)
    _, task = add_test_task(pm, project, person["skill"])
    members = {"employee_ids": [pid]}
    assert pm.post(task + "/assign_team", json=members).status_code == 200
    busy = admin.put(path + "/status", json={"active": False})
    assert busy.status_code == 409 and "Regression task" in busy.json()["message"]
    assert pm.post(task + "/complete").status_code == 200
    assert admin.put(path + "/status", json={"active": False}).status_code == 200
    assert worker.get("/api/v1/session").status_code == 401
    assert admin.put("/api/admin/accounts/status", json={**lock, "locked": False}).status_code == 409
    assert pid not in {row["personId"] for row in pm.get("/api/employees").json()}
    _, later = add_test_task(pm, project, person["skill"])
    assert pm.post(later + "/assign_team", json=members).status_code == 409
    assert pm.delete(f"/api/project/{project}").status_code == 200

    own = admin.get("/api/v1/session").json()["personId"]
    assert admin.put("/api/admin/accounts/status", json={"email": own, "locked": True}).status_code == 409


def test_admin_imports_csv(graph_clients, admin_client):
    admin, pid = admin_client, f"QA-{secrets.token_hex(4)}"
    head = "personId,personName,gmail,costPerHour\n"
    good = f"{head}{pid},Nhân viên,{pid}@example.test,20\n".encode()

    def send(content):
        return admin.post("/api/admin/employees/import", files={"people": ("people.csv", content, "text/csv")})

    assert send(good.replace(b",20", b",x")).status_code == 422
    assert send("personId\nĐ".encode("utf-16")).status_code == 422
    assert send(head.encode()).status_code == 422
    assert send(good).status_code == 200
    assert pid in {row["personId"] for row in admin.get("/api/admin/employees").json()}


def test_task_rules_and_budget_warning(graph_clients, admin_client):
    pm, _, person = graph_clients
    member = add_test_employee(admin_client, person["skill"], costPerHour=10)
    project = create_test_project(pm, budget=100)
    outside = {"taskName": "Late", "startDate": "2027-01-30", "endDate": "2027-02-01"}
    assert pm.post(f"/api/project/{project}/addTask", json=outside).status_code == 422
    _, first = add_test_task(pm, project, person["skill"], hours=8)
    _, second = add_test_task(pm, project, person["skill"], start="2027-01-11", end="2027-01-15", hours=3)
    assert pm.put(first, json=outside).status_code == 422
    members = {"employee_ids": [member["personId"]]}

    assert pm.post(first + "/assign_team", json=members).status_code == 200
    teams = pm.post(second + "/recommend_teams").json()
    # 8 hours at 10 USD are committed, so 3 more hours at 10 USD or more exceed the budget of 100 USD.
    assert teams
    for team in teams:
        projected = 80 + team["estimatedCost"]
        assert team["budgetWarning"] == ({"budget": 100, "projected": projected} if projected > 100 else None)
    assert any(team["budgetWarning"] for team in teams)
    assert pm.post(second + "/assign_team", json=members).status_code == 200

    assert pm.post(first + "/complete").status_code == 200
    edit = {"taskName": "Changed", "startDate": "2027-01-04", "endDate": "2027-01-05"}
    assert pm.put(first, json=edit).status_code == 409
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_replacing_a_member_moves_the_remaining_work(graph_clients, admin_client):
    pm, _, person = graph_clients
    leaving, joining, busy = (add_test_employee(admin_client, person["skill"])["personId"] for _ in range(3))
    start, end = date.today() - timedelta(days=7), date.today() + timedelta(days=13)
    project = create_test_project(pm, start.isoformat(), end.isoformat())
    days = Schedule(start, end, 0, 1).workdays
    dates = {"start": start.isoformat(), "end": end.isoformat(), "hours": days * 8}
    task_id, task = add_test_task(pm, project, person["skill"], **dates)
    _, other = add_test_task(pm, project, person["skill"], **dates)
    change = {"leavingId": leaving, "joiningId": joining}
    assert pm.post(task + "/replace_member", json=change).status_code == 409
    assert pm.post(task + "/assign_team", json={"employee_ids": [leaving]}).status_code == 200
    assert pm.post(other + "/assign_team", json={"employee_ids": [busy]}).status_code == 200

    options = {row["employeeId"] for row in pm.get(f"{task}/replacements/{leaving}").json()}
    assert joining in options and not options & {leaving, busy}
    assert pm.post(task + "/replace_member", json={**change, "joiningId": busy}).status_code == 409
    replaced = pm.post(task + "/replace_member", json=change)
    assert replaced.status_code == 200, replaced.text
    team = pm.get(task + "/details_view").json()["assignedTeam"]
    assert [member["employeeId"] for member in team] == [joining]

    def percent(pid):
        return next(row["availabilityPercent"] for row in pm.get("/api/employees").json() if row["personId"] == pid)

    assert (percent(leaving), percent(joining)) == (100, 0)
    assert pm.post(task + "/complete").status_code == 200

    def level(pid):
        rows = pm.get(f"/api/v1/employees/{pid}/skills").json()
        return next(row["score"] for row in rows if row["skill_name"] == person["skill"])

    assert (level(leaving), level(joining)) == (3, pytest.approx(3.3))
    past = pm.get(f"/api/v1/employees/{leaving}/project-history").json()[0]["tasksDone"]
    assert [(item["taskId"], item["status"]) for item in past] == [(task_id, "Left team")]
    assert pm.delete(f"/api/project/{project}").status_code == 200


def test_zero_point_approval_adds_no_skill(graph_clients):
    pm, employee, person = graph_clients
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        missing = session.run(
            """
            MATCH (p:Person {personId: $id}), (s:Skill)
            WHERE s.skill_name IS NOT NULL AND NOT EXISTS { (p)-[:HAS_SKILL]->(s) }
            RETURN s.skill_name LIMIT 1
            """,
            id=person["id"],
        ).single().value()
    name = f"Attendance {secrets.token_hex(4)}"
    sent = employee.post(
        "/api/request-certification", data={"certName": name},
        files={"evidence": ("qa.pdf", b"%PDF-1.4\n%%EOF", "application/pdf")},
    )
    decision = {"requestId": sent.json()["requestId"], "action": "Approve", "points": 0, "targetSkill": missing}
    assert pm.post("/api/process-request", json=decision).status_code == 200
    profile = f"/api/v1/employees/{person['id']}"
    assert missing not in {row["skill_name"] for row in employee.get(profile + "/skills").json()}
    assert name in employee.get(profile).text
    assert "được cộng" not in employee.post(f"/api/notifications/{person['id']}").json()[0]["message"]


def test_shared_learning_needs_match_the_position(graph_clients, admin_client):
    _, _, person = graph_clients
    designer = add_test_employee(admin_client, person["skill"], position="UI/UX Designer")
    account = {"email": designer["gmail"], "password": secrets.token_urlsafe(24), "role": "Employee"}
    created = admin_client.post("/api/admin/accounts", json={**account, "personId": designer["personId"]})
    assert created.status_code == 200, created.text
    client = TestClient(app)
    assert sign_in(client, account["email"], account["password"]).status_code == 200
    gaps = client.get(f"/api/v1/employees/{designer['personId']}/learning-path").json()["skillsGap"]
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        used = set(session.run(
            "MATCH (:Person {position: 'UI/UX Designer'})-[:HAS_SKILL]->(s:Skill) RETURN DISTINCT s.skill_name"
        ).value())
    assert gaps and {gap["skillName"] for gap in gaps} <= used


def test_projects_without_a_manager_get_one(graph_clients):
    pm, _, _ = graph_clients
    project = create_test_project(pm)
    email = pm.get("/api/v1/session").json()["personId"]
    with create_driver() as driver, driver.session(database=DATABASE) as session:
        session.run("MATCH ()-[m:MANAGES]->(:Project {projectId: $id}) DELETE m", id=project).consume()
        assert project not in {row["projectId"] for row in pm.get("/api/projects").json()}
        with pytest.raises(ValueError, match="active project manager"):
            assign_unmanaged_projects(session, "missing@example.test")
        assert assign_unmanaged_projects(session, email.upper()) >= 1
        assert assign_unmanaged_projects(session, email) == 0
    assert project in {row["projectId"] for row in pm.get("/api/projects").json()}
    assert pm.delete(f"/api/project/{project}").status_code == 200
