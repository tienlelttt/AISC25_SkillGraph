# *******************************************************
# FULL PIPELINE: Neo4j + Match Score + Team Optimization
# *******************************************************

from neo4j import GraphDatabase, basic_auth
from typing import Dict, Any, List
from pulp import LpProblem, LpMaximize, LpMinimize, LpVariable, LpBinary, lpSum, LpStatus, PULP_CBC_CMD
# -------------------- CẤU HÌNH KẾT NỐI NEO4J --------------------
URI = "neo4j+s://3186d200.databases.neo4j.io"
USER = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________"
DATABASE = "neo4j"  # hoặc tên database của bạn

driver = GraphDatabase.driver(URI, auth=basic_auth(USER, PASSWORD))
try:
    with driver.session(database="neo4j") as session:
        result = session.run("RETURN '✅ Kết nối Neo4j Aura thành công!' AS msg")
        print(result.single()["msg"])
except Exception as e:
    print("❌ Kết nối thất bại:", e)
finally:
    driver.close()

# -------------------- 1️⃣ LẤY DỮ LIỆU TỪ NEO4J --------------------
def get_candidates_and_requirements(project_id: str, driver) -> Dict[str, Any]:
    """
    Lấy yêu cầu kỹ năng dự án và dữ liệu ứng viên từ Neo4j.
    """
    query = """
    // 1. Lấy tất cả yêu cầu kỹ năng của dự án mục tiêu (sẽ dùng để lọc cứng)
    MATCH (proj:Project {projectId: $project_id})-[r_req:REQUIRES_SKILL]->(s_req:Skill)
    WITH proj, collect({skill_name: s_req.skill_name, required_level: r_req.requiredLevel, priority: r_req.priority}) AS requirements_data

    // 2. Lấy tất cả Person (ứng viên)
    MATCH (p:Person)
    
    // ====================== ÁP DỤNG LỌC CỨNG (HARD FILTERS) =========================
    WHERE 
        // Lọc 1: Mức độ có sẵn (available > 0)
        p.available > 0
        
        // Lọc 2: KHÔNG BỎ SÓT KỸ NĂNG HIGH-PRIORITY
        AND NOT EXISTS { 
            // Tìm tất cả yêu cầu HIGH của dự án
            MATCH (proj)-[r_req_high:REQUIRES_SKILL]->(s_req_high:Skill)
            WHERE r_req_high.priority = 'HIGH'
            
            // Đảm bảo rằng KHÔNG TÌM THẤY yêu cầu HIGH nào mà ứng viên p KHÔNG đáp ứng
            AND NOT EXISTS { 
                MATCH (p)-[r_has:HAS_SKILL]->(s_req_high)
                WHERE toFloat(r_has.levelSkill) >= toFloat(r_req_high.requiredLevel) // Chuyển sang Float để so sánh
            }
        }
    // =================================================================================

    // 3. Lấy các kỹ năng SỞ HỮU (bao gồm cả dữ liệu tương đương) cho ứng viên đã lọc
    OPTIONAL MATCH (p)-[r_has:HAS_SKILL]->(s:Skill)
    // Tối ưu: Chỉ MATCH IS_EQUIVALENT_TO từ Skill sở hữu đến Skill yêu cầu (s_req)
    OPTIONAL MATCH (s)-[r_equiv:IS_EQUIVALENT_TO]->(s_req_target:Skill)
    
    // Gộp dữ liệu
    WITH requirements_data, p.personId AS person_id, p.personName AS person_name, 
         p.costPerHour AS cost_per_hour, p.available AS availability,
         collect(DISTINCT {skill_name: s.skill_name, level: r_has.levelSkill}) AS person_skills,
         collect(DISTINCT {from: s.skill_name, to: s_req_target.skill_name, score: r_equiv.equivalenceScore}) AS equivalent_skills_data
    
    RETURN {
        person_id: person_id,
        person_name: person_name,
        cost: cost_per_hour,
        available: availability,
        skills: person_skills,
        equivalent_data: equivalent_skills_data
    } AS candidate_data, requirements_data
    """
    with driver.session(database=DATABASE) as session:
        result = session.run(query, project_id=project_id).single()
    if result:
        return {
            "requirements": result.get("requirements_data", []),
            "candidates": result.get("candidate_data", [])
        }
    else:
        return {"requirements": [], "candidates": []}

# -------------------- 2️⃣ TÍNH MATCH SCORE --------------------
def calculate_match_score(candidate: Dict[str, Any], requirements: List[Dict[str, Any]]) -> float:
    """
    Tính Match Score dựa trên kỹ năng trực tiếp và tương đương.
    """
    skill_map = {s['skill_name']: float(s.get('level', 0)) for s in candidate.get('skills', []) if s.get('level') is not None}
    equiv_map = {}
    for eq in candidate.get('equivalent_data', []):
        req_skill = eq['to']
        equiv_skill = eq['from']
        equiv_score = eq['score']
        if req_skill not in equiv_map:
            equiv_map[req_skill] = {}
        equiv_map[req_skill][equiv_skill] = float(equiv_score)

    total_numerator = 0.0
    total_denominator = 0.0
    priority_map = {"HIGH": 5.0, "MEDIUM": 3.0, "LOW": 1.0}

    for req in requirements:
        skill_name = req['skill_name']
        required_level = float(req.get('required_level', 0))
        priority = priority_map.get(req.get('priority', 'LOW').upper(), 1.0)
        if required_level <= 0: continue

        direct_level = skill_map.get(skill_name, 0.0)
        max_equiv_level = 0.0
        if skill_name in equiv_map:
            for equiv_skill, equiv_score in equiv_map[skill_name].items():
                max_equiv_level = max(max_equiv_level, skill_map.get(equiv_skill, 0.0) * equiv_score)

        effective_level = max(direct_level, max_equiv_level)
        contribution_level = min(effective_level, required_level)
        skill_contribution = (contribution_level / required_level) * priority
        total_numerator += skill_contribution
        total_denominator += priority

    if total_denominator == 0:
        return 0.0
    return round((total_numerator / total_denominator) * 100, 2)

# -------------------- 3️⃣ TỰ ĐỘNG TÍNH BALANCE_ALPHA --------------------
def auto_balance_alpha(candidate_data: List[Dict[str, float]], scale: float = 0.5) -> float:
    if not candidate_data:
        return 0.01
    total_score = sum(c['match_score'] / 100 for c in candidate_data)
    total_cost = sum(c['cost'] for c in candidate_data)
    if total_cost == 0:
        return 0.01
    BALANCE_ALPHA = (total_score / total_cost) * scale
    return round(BALANCE_ALPHA, 5)

# -------------------- 4️⃣ TỐI ƯU HÓA TEAM --------------------
def optimize_team(strategy: str, candidate_data: List[Dict[str, Any]], min_size: int):
    candidate_map = {c['person_id']: (c['match_score'] / 100, c['cost']) for c in candidate_data}
    candidate_ids = list(candidate_map.keys())
    model = LpProblem(f"Team_Optimization_{strategy}", LpMaximize)
    x = LpVariable.dicts("Select", candidate_ids, 0, 1, LpBinary)
    total_match_score = lpSum([x[i] * candidate_map[i][0] for i in candidate_ids])
    total_cost = lpSum([x[i] * candidate_map[i][1] for i in candidate_ids])
    total_members = lpSum([x[i] for i in candidate_ids])

    model += total_members >= min_size, "Min_Team_Size"

    if strategy == "Expert Team":
        model += total_match_score 
    elif strategy == "Cost-Effective Team":
        model.sense = LpMinimize
        model += total_cost
        model += total_match_score >= 0.6 * total_members, "Match_Score_Constraint"
    elif strategy == "Balanced Team":
        BALANCE_ALPHA = auto_balance_alpha(candidate_data)
        model += total_match_score - BALANCE_ALPHA * total_cost, "Balanced_Objective"

    model.solve(PULP_CBC_CMD(msg=False))

    if LpStatus[model.status] == "Optimal":
        selected_team = [c for c in candidate_data if x[c['person_id']].varValue > 0.5]
        final_score_sum = sum(c['match_score'] / 100 for c in selected_team)
        final_cost = sum(c['cost'] for c in selected_team)
        team_size = len(selected_team)
        print(f"\n--- KẾT QUẢ CHO {strategy.upper()} ---")
        print(f"Thành viên ({team_size}): {[c['person_id'] for c in selected_team]}")
        print(f"Tổng Match Score: {final_score_sum * 100:.2f}%")
        print(f"Tổng Chi phí: ${final_cost:.2f} / giờ")
        return selected_team
    else:
        print(f"Không tìm thấy giải pháp Tối ưu cho {strategy} (Status: {LpStatus[model.status]}).")
        return []

# -------------------- 5️⃣ KHỐI MAIN --------------------
if __name__ == '__main__':
    PROJECT_ID = "P001"
    MIN_TEAM_SIZE = 3

    try:
        driver = GraphDatabase.driver(URI, auth=basic_auth(USER, PASSWORD))
        print(f"--- ĐANG LỌC VÀ TẢI DỮ LIỆU CHO DỰ ÁN {PROJECT_ID} ---")
        project_data = get_candidates_and_requirements(PROJECT_ID, driver)

        # 1. Tính match score cho từng ứng viên
        for candidate in project_data['candidates']:
            candidate['match_score'] = calculate_match_score(candidate, project_data['requirements'])

        print(f"Tổng số ứng viên đủ điều kiện: {len(project_data['candidates'])}")

        if len(project_data['candidates']) < MIN_TEAM_SIZE:
            print("❌ KHÔNG ĐỦ ỨNG VIÊN ĐỂ LẬP ĐỘI THEO KÍCH THƯỚC TỐI THIỂU.")
        else:
            optimize_team("Expert Team", project_data['candidates'], MIN_TEAM_SIZE)
            optimize_team("Cost-Effective Team", project_data['candidates'], MIN_TEAM_SIZE)
            optimize_team("Balanced Team", project_data['candidates'], MIN_TEAM_SIZE)

    except Exception as e:
        print(f"\n❌ LỖI HỆ THỐNG: {e}")
    finally:
        if 'driver' in locals() and driver:
            driver.close()
