"""Neo4j queries for the employee dashboard."""

from fastapi import HTTPException

from skillgraph.config import AVAILABILITY, DATABASE
from skillgraph.services.course_catalog import get_courses_for_gaps


def get_employee_for_api(employee_id: str, driver):
    with driver.session(database=DATABASE) as session:
        row = session.run(
            f"""
            MATCH (p:Person {{personId: $id}})
            {AVAILABILITY}
            RETURN p.personId AS personId, p.personName AS personName, p.gmail AS gmail,
                   p.position AS position, p.department AS department,
                   p.experienceYears AS experienceYears, availability AS available,
                   p.certification AS certifications
            """,
            id=employee_id,
        ).single()
    if not row:
        raise HTTPException(404, "Employee not found.")
    data = row.data()
    data["certifications"] = [
        {"name": name.strip()} for name in (data["certifications"] or "").split(",") if name.strip()
    ]
    data["projectStatus"] = "Available" if data["available"] > 0 else "Unavailable"
    return data


def get_skills_for_api(employee_id: str, driver):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (:Person {personId: $id})-[h:HAS_SKILL]->(s:Skill)
            RETURN coalesce(s.skill_name, s.skillName) AS skill_name, h.levelSkill AS score, h.trend AS trend
            ORDER BY score DESC, skill_name
            """,
            id=employee_id,
        ).data()


def get_history_for_api(employee_id: str, driver, manager=None):
    with driver.session(database=DATABASE) as session:
        return session.run(
            """
            MATCH (:Person {personId: $id})-[w:WORK_ON|WORKED_ON|LEFT_TASK]->(t:Task)
            WHERE t.status IN ['In-Progress', 'In Progress', 'Completed']
            WITH t, max(w.feedback) AS feedback,
                 CASE WHEN 'LEFT_TASK' IN collect(type(w)) THEN 'Left team' ELSE t.status END AS status
            MATCH (p:Project)-[:CONTAIN_TASK]->(t)
            WHERE $manager IS NULL OR EXISTS { (:Account {email: $manager})-[:MANAGES]->(p) }
            OPTIONAL MATCH (t)-[:REQUIRES]->(s:Skill)
            WITH p, t, feedback, status, collect(DISTINCT coalesce(s.skill_name, s.skillName)) AS skills
            ORDER BY t.tStartDate, t.taskId
            WITH p, collect({
                taskId: t.taskId, taskName: t.taskName, status: status,
                feedback: feedback, skills: skills,
                archived: t.archivedAt IS NOT NULL OR p.archivedAt IS NOT NULL
            }) AS tasksDone
            RETURN p.projectName AS projectName, toString(p.pStartDate) AS pStartDate,
                   toString(p.pEndDate) AS pEndDate,
                   CASE WHEN any(t IN tasksDone WHERE NOT t.archived AND t.status IN ['In-Progress', 'In Progress'])
                        THEN 'In-Progress' WHEN p.archivedAt IS NOT NULL THEN 'Archived'
                        ELSE 'Completed' END AS projectStatus, tasksDone
            ORDER BY projectStatus DESC, pEndDate DESC, projectName
            """,
            id=employee_id, manager=manager,
        ).data()


def _get_mentors_for_gaps(session, person_id, list_of_gap_objects):
    # (Giữ nguyên logic hàm này)
    if not list_of_gap_objects:
        return {}
    mentor_query = """
    UNWIND $gaps AS gap
    MATCH (s:Skill {skill_name: gap.skillName})
    MATCH (m:Person)-[h:HAS_SKILL]->(s)
    WHERE m.personId <> $person_id AND m.deactivatedAt IS NULL AND h.levelSkill >= gap.requiredLevel
    WITH s, m, h ORDER BY h.levelSkill DESC, m.personId
    RETURN s.skill_name AS skillName,
           collect(DISTINCT {
               mentorName: m.personName,
               mentorEmail: m.gmail,
               level: h.levelSkill
           })[..3] AS mentors
    """
    results = session.run(mentor_query, person_id=person_id, gaps=list_of_gap_objects)
    return {row["skillName"]: row["mentors"] for row in results}


def get_learning_path_for_api(employee_id: str, driver):
    query_mandatory = """
    // --- PHẦN 1: TRỰC TIẾP (Direct Match) ---
    MATCH (p:Person {personId: $id})-[:WORK_ON|WORKED_ON]->(t:Task)
    WHERE t.archivedAt IS NULL AND t.status IN ['In-Progress', 'In Progress']
    WITH DISTINCT p, t
    MATCH (proj:Project)-[:CONTAIN_TASK]->(t)
    WHERE proj.archivedAt IS NULL
    MATCH (t)-[r:REQUIRES]->(s:Skill)
    MATCH (p)-[h:HAS_SKILL]->(s)

    WITH proj, t, s, r.requiredLevel AS requiredLevel, h.levelSkill AS currentLevel, r.priority AS skillPriority, (r.requiredLevel - h.levelSkill) AS gap
    WHERE gap > 0 AND currentLevel > 0

    RETURN
        proj.projectName AS projectName,
        proj.projectId AS projectId,
        t.taskName AS taskName,
        t.taskId AS taskId,
        s.skill_name AS skillName,
        currentLevel,
        requiredLevel,
        // Hệ số 3.0: Ưu tiên cao nhất
        (skillPriority * 3.0) + (1.0 - (gap / 4.0)) AS lpsScore,
        "mandatory" AS gapType,
        3 AS priority

    UNION

    // --- PHẦN 2: TƯƠNG ĐƯƠNG (Equivalent Match) ---
    MATCH (p:Person {personId: $id})-[:WORK_ON|WORKED_ON]->(t:Task)
    WHERE t.archivedAt IS NULL AND t.status IN ['In-Progress', 'In Progress']
    WITH DISTINCT p, t
    MATCH (proj:Project)-[:CONTAIN_TASK]->(t)
    WHERE proj.archivedAt IS NULL
    MATCH (t)-[r:REQUIRES]->(reqSkill:Skill)

    // Chỉ xét skill quan trọng (Priority > 1) và chưa có
    WHERE r.priority > 1 AND NOT (p)-[:HAS_SKILL]->(reqSkill)

    // Tìm skill tương đương đang có
    MATCH (p)-[h:HAS_SKILL]->(ownedSkill:Skill)-[:IS_EQUIVALENT_TO]-(reqSkill)

    WITH proj, t, reqSkill, h.levelSkill AS currentLevel, // Mượn level tương đương
         r.requiredLevel AS requiredLevel, r.priority AS skillPriority,
         (r.requiredLevel - h.levelSkill) AS gap

    WHERE gap >= 0

    RETURN
        proj.projectName AS projectName,
        proj.projectId AS projectId,
        t.taskName AS taskName,
        t.taskId AS taskId,
        reqSkill.skill_name AS skillName, // Đề xuất học skill mới
        currentLevel,
        requiredLevel,
        // Hệ số 1.5: Ưu tiên nhì (Học chuyển đổi)
        (skillPriority * 1.5) + (1.0 - (gap / 4.0)) AS lpsScore,
        "mandatory" AS gapType,
        3 AS priority

    UNION

    // --- PHẦN 3: LỖ HỔNG TEAM (Team Gap - Trong Task đang làm) ---
    MATCH (p:Person {personId: $id})-[:WORK_ON|WORKED_ON]->(t:Task)
    WHERE t.archivedAt IS NULL AND t.status IN ['In-Progress', 'In Progress']
    WITH DISTINCT p, t
    MATCH (proj:Project)-[:CONTAIN_TASK]->(t)
    WHERE proj.archivedAt IS NULL
    MATCH (t)-[r:REQUIRES]->(reqSkill:Skill)

    WHERE r.priority > 1
      AND NOT (p)-[:HAS_SKILL]->(reqSkill) // Mình chưa có
      AND NOT EXISTS { // Mình không có tương đương
          MATCH (p)-[:HAS_SKILL]->()-[:IS_EQUIVALENT_TO]-(reqSkill)
      }
      AND NOT EXISTS { // Đồng nghiệp CÙNG TASK cũng không ai có (hoặc tương đương)
          MATCH (coworker:Person)-[:WORK_ON|WORKED_ON]->(t)
          WHERE coworker.personId <> p.personId
            AND (
                (coworker)-[:HAS_SKILL]->(reqSkill) OR
                (coworker)-[:HAS_SKILL]->()-[:IS_EQUIVALENT_TO]-(reqSkill)
            )
      }

    WITH proj, t, reqSkill, 0.0 AS currentLevel,
         r.requiredLevel AS requiredLevel, r.priority AS skillPriority,
         (r.requiredLevel - 0.0) AS gap

    RETURN
        proj.projectName AS projectName,
        proj.projectId AS projectId,
        t.taskName AS taskName,
        t.taskId AS taskId,
        reqSkill.skill_name AS skillName,
        currentLevel,
        requiredLevel,
        // Hệ số 1.0: Ưu tiên ba (Học mới từ đầu để lấp lỗ hổng)
        (skillPriority * 1.0) + (1.0 - (gap / 4.0)) AS lpsScore,
        "mandatory" AS gapType,
        3 AS priority
    ORDER BY lpsScore DESC
    """

    # 2. QUERY RECOMMENDED (Priority 2) - LOGIC MỚI (TEAM SUPPORT)
    # =========================================================
    query_recommended = """
    // --- PHẦN 1: TRỰC TIẾP (Direct Match) ---
    // (Giữ nguyên logic cũ: Có skill, Level > 0, Gap > 0)
    MATCH (p:Person {personId: $id})
    MATCH (rec:Recommendation)-[:INCLUDES_PERSON]->(p)
    MATCH (task:Task)-[:HAS_RECOMMENDATION]->(rec)
    WHERE task.archivedAt IS NULL AND coalesce(task.status, 'Planning') IN ['Planning', 'Pending']
    MATCH (proj:Project)-[:CONTAIN_TASK]->(task)
    WHERE proj.archivedAt IS NULL
    MATCH (task)-[r:REQUIRES]->(skill:Skill)
    MATCH (p)-[h:HAS_SKILL]->(skill)

    WITH skill, h.levelSkill AS currentLevel,
         MAX(r.requiredLevel) AS requiredLevel, MAX(r.priority) AS skillPriority,
         COLLECT(DISTINCT proj.projectName) AS projectNames, COLLECT(DISTINCT proj.projectId) AS projectIds,
         COLLECT(DISTINCT task.taskName) AS taskNames, COLLECT(DISTINCT task.taskId) AS taskIds

    WITH skill.skill_name AS skillName, currentLevel, requiredLevel, skillPriority, (requiredLevel - currentLevel) AS gap, projectNames, projectIds, taskNames, taskIds
    WHERE gap > 0 AND currentLevel > 0

    RETURN
        COALESCE(projectNames[0], 'Rec Task') AS projectName, COALESCE(projectIds[0], 'REC') AS projectId,
        COALESCE(taskNames[0], 'Task') AS taskName, COALESCE(taskIds[0], 'T-REC') AS taskId,
        skillName, currentLevel, requiredLevel,
        (skillPriority * 3.0) + (1.0 - (gap / 4.0)) AS lpsScore, // Điểm cao nhất
        "project" AS gapType, 2 AS priority

    UNION

    // --- PHẦN 2: TƯƠNG ĐƯƠNG (Equivalent) ---
    // (Chưa có skill, Có skill tương đương, Priority > 1)
    MATCH (p:Person {personId: $id})
    MATCH (rec:Recommendation)-[:INCLUDES_PERSON]->(p)
    MATCH (task:Task)-[:HAS_RECOMMENDATION]->(rec)
    WHERE task.archivedAt IS NULL AND coalesce(task.status, 'Planning') IN ['Planning', 'Pending']
    MATCH (proj:Project)-[:CONTAIN_TASK]->(task)
    WHERE proj.archivedAt IS NULL
    MATCH (task)-[r:REQUIRES]->(reqSkill:Skill)

    // Lọc Priority > 1 ngay từ đầu
    WHERE r.priority > 1

    // Tìm skill tương đương
    MATCH (p)-[h:HAS_SKILL]->(ownedSkill:Skill)
    MATCH (ownedSkill)-[:IS_EQUIVALENT_TO]-(reqSkill)

    // Đảm bảo chưa có skill chính
    WHERE NOT (p)-[:HAS_SKILL]->(reqSkill)

    WITH reqSkill, h.levelSkill AS currentLevel,
         MAX(r.requiredLevel) AS requiredLevel, MAX(r.priority) AS skillPriority,
         COLLECT(DISTINCT proj.projectName) AS projectNames, COLLECT(DISTINCT proj.projectId) AS projectIds,
         COLLECT(DISTINCT task.taskName) AS taskNames, COLLECT(DISTINCT task.taskId) AS taskIds

    WITH reqSkill.skill_name AS skillName, currentLevel, requiredLevel, skillPriority, (requiredLevel - currentLevel) AS gap, projectNames, projectIds, taskNames, taskIds
    WHERE gap >= 0

    RETURN
        COALESCE(projectNames[0], 'Rec Task') AS projectName, COALESCE(projectIds[0], 'REC') AS projectId,
        COALESCE(taskNames[0], 'Task') AS taskName, COALESCE(taskIds[0], 'T-REC') AS taskId,
        skillName, currentLevel, requiredLevel,
        (skillPriority * 1.5) + (1.0 - (gap / 4.0)) AS lpsScore, // Điểm trung bình
        "project" AS gapType, 2 AS priority

    UNION

    // --- PHẦN 3: LỖ HỔNG TEAM (Team Gap) ---
    // (Chưa có skill, KHÔNG tương đương, Priority > 1, Team cũng KHÔNG ai có)
    MATCH (p:Person {personId: $id})
    MATCH (rec:Recommendation)-[:INCLUDES_PERSON]->(p)
    MATCH (task:Task)-[:HAS_RECOMMENDATION]->(rec)
    WHERE task.archivedAt IS NULL AND coalesce(task.status, 'Planning') IN ['Planning', 'Pending']
    MATCH (proj:Project)-[:CONTAIN_TASK]->(task)
    WHERE proj.archivedAt IS NULL
    MATCH (task)-[r:REQUIRES]->(reqSkill:Skill)

    WHERE r.priority > 1
      AND NOT (p)-[:HAS_SKILL]->(reqSkill) // Mình chưa có
      AND NOT EXISTS { // Mình cũng không có tương đương
          MATCH (p)-[:HAS_SKILL]->(s)-[:IS_EQUIVALENT_TO]-(reqSkill)
      }
      AND NOT EXISTS { // Tìm đồng đội trong cùng Task (qua Recommendation) xem có ai gánh không
          MATCH (task)-[:HAS_RECOMMENDATION]->(r2:Recommendation)-[:INCLUDES_PERSON]->(coworker:Person)
          WHERE coworker.personId <> p.personId
          AND (
              (coworker)-[:HAS_SKILL]->(reqSkill) OR
              (coworker)-[:HAS_SKILL]->()-[:IS_EQUIVALENT_TO]-(reqSkill)
          )
      }

    // Nếu lọt qua hết các lưới lọc trên -> Phải học
    WITH reqSkill, 0.0 AS currentLevel,
         MAX(r.requiredLevel) AS requiredLevel, MAX(r.priority) AS skillPriority,
         COLLECT(DISTINCT proj.projectName) AS projectNames, COLLECT(DISTINCT proj.projectId) AS projectIds,
         COLLECT(DISTINCT task.taskName) AS taskNames, COLLECT(DISTINCT task.taskId) AS taskIds

    WITH reqSkill.skill_name AS skillName, currentLevel, requiredLevel, skillPriority, (requiredLevel - currentLevel) AS gap, projectNames, projectIds, taskNames, taskIds

    RETURN
        COALESCE(projectNames[0], 'Rec Task') AS projectName, COALESCE(projectIds[0], 'REC') AS projectId,
        COALESCE(taskNames[0], 'Task') AS taskName, COALESCE(taskIds[0], 'T-REC') AS taskId,
        skillName, currentLevel, requiredLevel,
        (skillPriority * 1.0) + (1.0 - (gap / 4.0)) AS lpsScore, // Điểm thấp nhất
        "project" AS gapType, 2 AS priority

    ORDER BY lpsScore DESC
    """


    # =========================================================
    # 3. QUERY STRATEGIC (Priority 1) - GIỮ CÔNG THỨC GỐC
    # =========================================================
    query_strategic = """
    MATCH (task:Task)-[r:REQUIRES]->(skill:Skill)
    WHERE task.archivedAt IS NULL AND task.status IN ['Planning', 'Pending', 'In-Progress', 'In Progress']

    // Tính tần suất và độ ưu tiên trung bình
    WITH skill,
         count(task) AS frequency,
         avg(r.requiredLevel) AS avgReqLevel,
         avg(r.priority) AS avgPriority

    MATCH (p:Person {personId: $id})
    // Chỉ gợi ý kỹ năng nhân viên đã có hoặc đồng nghiệp cùng vị trí đang dùng
    WHERE p.position IS NULL OR EXISTS {
        MATCH (peer:Person)-[:HAS_SKILL]->(skill)
        WHERE peer = p OR (peer.position = p.position AND peer.deactivatedAt IS NULL)
    }

    // FIX 1: Dùng OPTIONAL MATCH để tìm kỹ năng, kể cả khi user chưa học
    OPTIONAL MATCH (p)-[h:HAS_SKILL]->(s:Skill {skill_name: skill.skill_name})

    // FIX 2: Nếu h.levelSkill là NULL (chưa học), gán bằng 0.0 để tính toán được
    WITH skill.skill_name AS skillName, frequency, avgReqLevel, avgPriority,
         COALESCE(h.levelSkill, 0.0) AS currentLevel

    WITH *, (avgReqLevel - currentLevel) AS gap

    // FIX 3: Lọc chặt hơn (Gap > 0.01) để loại bỏ những kỹ năng đã đạt yêu cầu
    WHERE gap > 0.01

    // CÔNG THỨC GỐC CỦA BẠN: (Priority * 10 + Frequency)
    // Kỹ năng nào Quan trọng và Xuất hiện nhiều sẽ lên Top, bất kể Gap lớn hay nhỏ.
    WITH *, (avgPriority * 10 + frequency) AS rawScore

    RETURN
        "Strategic Skill" AS projectName,
        "Market Demand" AS taskName,
        skillName,
        currentLevel,
        avgReqLevel AS requiredLevel,
        rawScore AS lpsScore,
        "strategic" AS gapType,
        1 AS priority

    ORDER BY lpsScore DESC LIMIT 20
    """

    # === XỬ LÝ PYTHON: KHỬ TRÙNG & LẤY ĐÚNG SỐ LƯỢNG ===

    with driver.session(database=DATABASE) as session:
        # Chạy 3 query độc lập
        res_mandatory = session.run(query_mandatory, id=employee_id).data()
        res_recommended = session.run(query_recommended, id=employee_id).data()
        res_strategic = session.run(query_strategic, id=employee_id).data()

        final_list = []
        seen_skills = set()

        # 1. Xử lý MANDATORY
        for gap in res_mandatory:
            sname = gap['skillName']
            if sname not in seen_skills:
                # Cập nhật câu context có tên Task
                gap['sentence'] = f"Required for task \"{gap['taskName']}\" in project \"{gap['projectName']}\"."
                final_list.append(gap)
                seen_skills.add(sname)

        # 2. Xử lý RECOMMENDED
        for gap in res_recommended:
            sname = gap['skillName']
            if sname not in seen_skills:
                gap['sentence'] = f"Recommended for task \"{gap['taskName']}\"."
                final_list.append(gap)
                seen_skills.add(sname)

        # 3. Xử lý STRATEGIC
        count_strategic = 0
        for gap in res_strategic:
            if count_strategic >= 3: break
            sname = gap['skillName']
            if sname not in seen_skills:
                gap['sentence'] = f"Strategic skill based on market demand."
                final_list.append(gap)
                seen_skills.add(sname)
                count_strategic += 1

        if not final_list:
            return {"skillsGap": [], "mentors": {}, "courses": {"internal": [], "external": []}}

        mentors_map = _get_mentors_for_gaps(session, employee_id, final_list)
        courses_list = get_courses_for_gaps(final_list)

    return {
        "skillsGap": final_list,
        "mentors": mentors_map,
        "courses": courses_list
    }
