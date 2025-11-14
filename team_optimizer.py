# *******************************************************
# FULL PIPELINE: Neo4j -> Team Optimization (MILP)
# 
# PHIÊN BẢN CUỐI CÙNG (v1.1.1 + JSON Save)
#
# 1. Logic 'coverage_team': 2 bước (Ưu tiên Score, sau đó Cost).
# 2. Logic 'cost_effective_team': Tối ưu Cost (Score > 60%).
# 3. Logic 'balanced_team': v1.1.1 (Alpha + Clamping) 
#    -> Đã sửa lỗi "nổ tung" (exploding 33%).
# 4. Output: In ra ID (Tên) VÀ lưu vào file JSON.
# *******************************************************

from neo4j import GraphDatabase, basic_auth
from typing import Dict, Any, List, Tuple 
from pulp import (
    LpProblem,
    LpMaximize,
    LpMinimize,
    LpVariable,
    LpBinary,
    lpSum,
    LpStatus,
    PULP_CBC_CMD,
)
from collections import defaultdict
import traceback
import json # <--- IMPORT JSON

# -------------------- CONFIG --------------------
URI = "neo4j+ssc://3186d200.databases.neo4j.io"
USER = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________"
DATABASE = "neo4j"

# -------------------- 1. NEO4J ACCESS --------------------
def get_project_tasks(project_id: str, driver) -> List[Dict[str, Any]]:
    query = """
    MATCH (proj:Project {projectId: $project_id})-[r:CONTAIN_TASK]->(t:Task)
    WHERE t.status = 'Planning'
    RETURN 
        t.taskId AS taskId,
        t.workloadHours AS workloadHours,
        t.teamSize AS team_size 
    """
    with driver.session(database=DATABASE) as session:
        rows = session.run(query, project_id=project_id).data()
    tasks = []
    for r in rows:
        tasks.append({
            'taskId': r.get('taskId'),
            'workloadHours': float(r.get('workloadHours') or 1.0),
            'team_size': int(r.get('team_size') or 1)
        })
    return tasks

def get_task_requirements_and_candidates(task_id: str, driver) -> Dict[str, Any]:
    req_query = """
    MATCH (t:Task {taskId: $task_id})-[r_req:REQUIRES]->(s_req:Skill)
    RETURN collect({
        skill_name: s_req.skill_name,
        required_level: r_req.requiredLevel,
        priority: coalesce(r_req.priority, 1)
    }) AS task_requirements
    """

    cand_query = """
    MATCH (p:Person)
    WHERE coalesce(p.available, 0.0) > 0
    OPTIONAL MATCH (p)-[r_has:HAS_SKILL]->(s_has:Skill)
    OPTIONAL MATCH (s_has)-[r_equiv:IS_EQUIVALENT_TO]->(s_target:Skill)
    WITH p,
      collect(DISTINCT { skill_name: s_has.skill_name, level: r_has.levelSkill }) AS person_skills,
      collect(DISTINCT { from: s_has.skill_name, to: s_target.skill_name, score: r_equiv.equivalenceScore }) AS equivalent_data
    RETURN {
      person_id: p.personId,
      person_name: coalesce(p.personName, p.personId),
      cost: coalesce(p.costPerHour, 0.0),
      available: coalesce(p.available, 0.0),
      skills: [x IN person_skills WHERE x.skill_name IS NOT NULL AND x.level IS NOT NULL | 
              {skill_name: x.skill_name, level: toFloat(x.level)}],
      equivalent_data: [x IN equivalent_data WHERE x.from IS NOT NULL AND x.to IS NOT NULL AND x.score IS NOT NULL |
              {from: x.from, to: x.to, score: toFloat(x.score)}]
    } AS candidate_data
    """

    with driver.session(database=DATABASE) as session:
        req_rows = session.run(req_query, task_id=task_id).data()
        raw_reqs = req_rows[0]['task_requirements'] if (req_rows and req_rows[0]['task_requirements']) else []
        reqs = raw_reqs if raw_reqs else []

        cand_rows = session.run(cand_query).data()
        cands = [r['candidate_data'] for r in cand_rows if r.get('candidate_data')]
    
    print(f"   [Debug] Task {task_id}: Found {len(reqs)} requirements, {len(cands)} candidates (available > 0).")
    return {'requirements': reqs, 'candidates': cands}


# -------------------- 2. CALCULATION HELPERS --------------------
def calculate_effective_level(person_data: Dict[str, Any], skill_name: str) -> float:
    skills = person_data.get('skills') or []
    equivalents = person_data.get('equivalent_data') or []
    skill_map = {s.get('skill_name'): float(s.get('level', 0)) for s in skills if s.get('skill_name')}
    direct = skill_map.get(skill_name, 0.0)
    best_equiv = 0.0
    for e in equivalents:
        frm = e.get('from')
        to = e.get('to')
        score = float(e.get('score', 0.0))
        if to == skill_name and frm:
            lvl = skill_map.get(frm, 0.0)
            best_equiv = max(best_equiv, lvl * score)
    return max(direct, best_equiv)

def calculate_final_match_score(team_person_ids: List[str],
                                candidates: List[Dict[str, Any]],
                                requirements: List[Dict[str, Any]],
                                max_skills_per_person: int = None) -> float:
    id_to_cand = {c['person_id']: c for c in candidates}
    team_candidates = [id_to_cand[i] for i in team_person_ids if i in id_to_cand]

    reqs = {
        r['skill_name']: {
            'level': float(r.get('required_level', 0.0)),
            'priority': float(r.get('priority', 1.0))
        }
        for r in requirements if r.get('skill_name') and float(r.get('required_level', 0.0)) > 0
    }

    if not reqs or not team_candidates:
        return 0.0
    
    # Sửa lỗi: Nếu total_priority = 0 (do các skill có Prio=0)
    raw_total_priority = sum(meta['priority'] for meta in reqs.values())
    total_priority = raw_total_priority if raw_total_priority > 0 else 1.0

    person_skill_count = {p['person_id']: 0 for p in team_candidates}
    numerator = 0.0

    for skill_name, meta in reqs.items():
        req_level = meta['level']
        priority = meta['priority']
        
        # Sửa lỗi: Nếu req_level = 0
        if req_level <= 0:
            continue
            
        best_lvl = 0.0
        best_person_id = None
        for person in team_candidates:
            pid = person['person_id']
            if max_skills_per_person and person_skill_count[pid] >= max_skills_per_person:
                continue
            eff_lvl = calculate_effective_level(person, skill_name)
            if eff_lvl > best_lvl:
                best_lvl = eff_lvl
                best_person_id = pid
        if best_lvl <= 0:
            numerator += 0.0
        else:
            coverage = min(best_lvl, req_level) / req_level
            numerator += coverage * priority
            if best_person_id:
                person_skill_count[best_person_id] += 1
    
    # Nếu raw_total_priority = 0, trả về 0%
    if raw_total_priority == 0:
        return 0.0
        
    return round((numerator / total_priority) * 100, 2)

# -------------------- 3. MILP SOLVER --------------------
def solve_team_optimization_milp(data: Dict[str, Any], team_size: int = 1, alpha: float = 0.6, max_skills_per_person: int = None) -> Dict[str, Any]:
    requirements = data.get("requirements", [])
    candidates = data.get("candidates", [])

    required_skills = {}
    for req in requirements:
        skill_name = req["skill_name"]
        req_level = float(req.get("required_level", 0.0))
        pr = float(req.get("priority", 1.0))
        if req_level <= 0 or pr <= 0:
            continue
        required_skills[skill_name] = {"level": req_level, "priority": pr}

    if not required_skills:
        return {"error": "N/A - No valid skill requirements found."}

    P = [c["person_id"] for c in candidates]
    S = list(required_skills.keys())
    cost = {c["person_id"]: float(c.get("cost", 0.0)) for c in candidates}

    eff_levels_map = defaultdict(dict)
    for c in candidates:
        pid = c["person_id"]
        for s in S:
            eff_levels_map[pid][s] = calculate_effective_level(c, s)

    if len(P) < team_size:
        status_msg = f'Infeasible: Not enough available candidates ({len(P)}) to form team of {team_size}'
        return {
            'coverage_team': {'status': status_msg},
            'cost_effective_team': {'status': status_msg},
            'balanced_team': {'status': status_msg}
        }

    results = {}

    def setup_milp_model(team_size: int, objective_type: str = "coverage"):
        model = LpProblem("Team_Optimization", LpMaximize)
        if objective_type == "cost":
            model.sense = LpMinimize
            
        X = LpVariable.dicts("Select", P, 0, 1, LpBinary)
        Cov = LpVariable.dicts("Cov", ((i, s) for i in P for s in S), 0, 1, LpBinary)

        model += lpSum([X[i] for i in P]) == team_size, "ExactTeamSize"

        for s in S:
            model += lpSum([Cov[i, s] for i in P]) <= 1, f"SkillCoveredOnce_{s}"

        if max_skills_per_person:
            for i in P:
                model += lpSum([Cov[i, s] for s in S]) <= max_skills_per_person * X[i], f"MaxSkillsPerPerson_{i}"

        for i in P:
            for s in S:
                model += Cov[i, s] <= X[i], f"CoverOnlyIfSelected_{i}_{s}"

        numerator = lpSum([Cov[i, s] * min(eff_levels_map[i][s], required_skills[s]["level"]) / required_skills[s]["level"] * required_skills[s]["priority"] for i in P for s in S])
        
        if objective_type == "coverage":
            model += numerator
        elif objective_type == "cost":
            model += lpSum([X[i] * cost[i] for i in P])
        
        return model, X, Cov, numerator

    
    # ----------------------------- 1. COVERAGE TEAM -----------------------------
    prob_cov_s1, X_cov_s1, Cov_cov_s1, numerator_s1 = setup_milp_model(team_size, "coverage")
    prob_cov_s1.solve(PULP_CBC_CMD(msg=0))
    status_cov_s1 = LpStatus[prob_cov_s1.status]
    
    max_raw_score_bound = 0.0 
    cost_of_coverage_team = 0.0 
    
    if status_cov_s1 != "Optimal":
        results["coverage_team"] = {"status": status_cov_s1}
        max_raw_score_bound = sum(r["priority"] for r in required_skills.values()) 
        cost_of_coverage_team = sum(cost.values()) 
    
    else:
        max_raw_score_bound = prob_cov_s1.objective.value() 
        
        prob_cov_s2, X_cov_s2, Cov_cov_s2, numerator_s2 = setup_milp_model(team_size, "cost")
        prob_cov_s2 += numerator_s2 >= (max_raw_score_bound - 1e-5), "MaintainMaxScore"
        
        prob_cov_s2.solve(PULP_CBC_CMD(msg=0))
        status_cov_s2 = LpStatus[prob_cov_s2.status]
        
        if status_cov_s2 == "Optimal":
            selected_people_cov = [i for i in P if X_cov_s2[i].varValue > 0.5]
            final_match_score_cov = calculate_final_match_score(selected_people_cov, candidates, requirements, max_skills_per_person)
            cost_of_coverage_team = round(sum(cost[i] for i in selected_people_cov), 2)
            
            results["coverage_team"] = {
                "status": status_cov_s2,
                "team_ids": selected_people_cov,
                "match_score": final_match_score_cov,
                "total_cost_per_hour": cost_of_coverage_team
            }
        else:
            selected_people_cov = [i for i in P if X_cov_s1[i].varValue > 0.5]
            final_match_score_cov = calculate_final_match_score(selected_people_cov, candidates, requirements, max_skills_per_person)
            cost_of_coverage_team = round(sum(cost[i] for i in selected_people_cov), 2)
            results["coverage_team"] = {
                "status": status_cov_s1,
                "team_ids": selected_people_cov,
                "match_score": final_match_score_cov,
                "total_cost_per_hour": cost_of_coverage_team
            }

    # ----------------------------- 2. COST-EFFECTIVE TEAM -----------------------------
    prob_cost, X_cost, Cov_cost, numerator_cost = setup_milp_model(team_size, "cost")
    min_score_target_raw = 0.6 * sum(r["priority"] for r in required_skills.values())
    
    prob_cost += numerator_cost >= min_score_target_raw, "MinCoverage60Percent"
    prob_cost.solve(PULP_CBC_CMD(msg=0))
    status_cost = LpStatus[prob_cost.status]
    
    cost_of_cost_effective_team = 0.0 
    min_raw_score_bound = 0.0 
        
    if status_cost == "Optimal":
        selected_people_cost = [i for i in P if X_cost[i].varValue > 0.5]
        actual_match_score = calculate_final_match_score(selected_people_cost, candidates, requirements, max_skills_per_person)
        cost_of_cost_effective_team = round(sum(cost[i] for i in selected_people_cost), 2)
        min_raw_score_bound = numerator_cost.value()
                
        results["cost_effective_team"] = {
            "status": status_cost,
            "team_ids": selected_people_cost,
            "match_score": actual_match_score,
            "total_cost_per_hour": cost_of_cost_effective_team
        }
    else:
        results["cost_effective_team"] = {"status": status_cost}
        cost_of_cost_effective_team = cost_of_coverage_team 
        min_raw_score_bound = max_raw_score_bound * 0.6

    # ----------------------------- 3. BALANCED TEAM (v1.1.1 - SỬA LỖI "NỔ TUNG") -----------------------------
    prob_bal, X_bal, Cov_bal, numerator_bal = setup_milp_model(team_size, "balanced")
    epsilon = 1e-6
    
    min_cost_bound = cost_of_cost_effective_team
    max_cost_bound = cost_of_coverage_team
    cost_range = max_cost_bound - min_cost_bound
    
    score_range = max_raw_score_bound - min_raw_score_bound 
    
    if cost_range < epsilon and score_range < epsilon:
        if "coverage_team" in results and results["coverage_team"].get("status", "").startswith("Optimal"):
             results["balanced_team"] = results["coverage_team"].copy()
             results["balanced_team"]["status"] = f"Optimal (As Coverage)"
        else:
             results["balanced_team"] = {"status": "Infeasible (Edge Case)"}

    elif cost_range < epsilon:
        if "coverage_team" in results and results["coverage_team"].get("status", "").startswith("Optimal"):
            results["balanced_team"] = results["coverage_team"].copy()
            results["balanced_team"]["status"] = f"Optimal (As Coverage)"
        else:
            results["balanced_team"] = {"status": "Infeasible (Edge Case)"}
            
    elif score_range < epsilon:
        if "cost_effective_team" in results and results["cost_effective_team"].get("status", "").startswith("Optimal"):
            results["balanced_team"] = results["cost_effective_team"].copy()
            results["balanced_team"]["status"] = f"Optimal (As Cost-Effective)"
        else:
            results["balanced_team"] = {"status": "Infeasible (Edge Case)"}
            
    else:
        total_cost_bal = lpSum([X_bal[i] * cost[i] for i in P])
        
        normalized_cost_term = (max_cost_bound - total_cost_bal) / cost_range
        normalized_score_term = (numerator_bal - min_raw_score_bound) / score_range
        
        # ✅ SỬA LỖI: THÊM 4 RÀNG BUỘC "KẸP" (CLAMPING)
        
        # Ràng buộc Cost: Phải nằm giữa Min và Max
        prob_bal += total_cost_bal <= (max_cost_bound + epsilon), "MaxCostConstraint"
        prob_bal += total_cost_bal >= (min_cost_bound - epsilon), "MinCostConstraint"
        
        # Ràng buộc Score: Phải nằm giữa Min và Max
        prob_bal += numerator_bal <= (max_raw_score_bound + epsilon), "MaxScoreConstraint"
        prob_bal += numerator_bal >= (min_raw_score_bound - epsilon), "MinScoreConstraint"
        
        # ✅ KẾT THÚC SỬA LỖI

        prob_bal += (alpha * normalized_score_term) + ((1 - alpha) * normalized_cost_term)
        prob_bal.solve(PULP_CBC_CMD(msg=0))
        
        status_bal = LpStatus[prob_bal.status]
        if status_bal == "Optimal":
            selected_people_bal = [i for i in P if X_bal[i].varValue > 0.5]
            actual_match_score = calculate_final_match_score(selected_people_bal, candidates, requirements, max_skills_per_person)
            results["balanced_team"] = {
                "status": status_bal,
                "team_ids": selected_people_bal,
                "match_score": actual_match_score,
                "total_cost_per_hour": round(sum(cost[i] for i in selected_people_bal), 2)
            }
        else:
            # Nếu vẫn lỗi (Infeasible), trả về Coverage (vì nó an toàn nhất)
            if "coverage_team" in results and results["coverage_team"].get("status", "").startswith("Optimal"):
                results["balanced_team"] = results["coverage_team"].copy()
                results["balanced_team"]["status"] = f"Optimal (As Coverage, Fallback)"
            else:
                results["balanced_team"] = {"status": status_bal}

    return results

# -------------------- 4. HÀM MAIN (CẬP NHẬT ĐỂ LƯU JSON) --------------------
def main(project_id: str):
    driver = None
    project_results = {} # <--- (MỚI) Tạo dict rỗng để lưu kết quả

    try:
        driver = GraphDatabase.driver(URI, auth=basic_auth(USER, PASSWORD))
        driver.verify_connectivity()
        print("Đã kết nối Neo4j...")

        tasks = get_project_tasks(project_id, driver)
        if not tasks:
            print(f"Không tìm thấy tasks (status='Planning') cho project {project_id}")
            return

        print(f"✅ Đã tìm thấy {len(tasks)} Tasks (Planning).")

        cand_query_all = """
            MATCH (p:Person) 
            RETURN p.personId AS person_id, p.personName AS person_name
        """
        with driver.session(database=DATABASE) as session:
            all_cand_rows = session.run(cand_query_all).data()
        id_to_name = {c["person_id"]: c.get("person_name", c.get("person_id")) for c in all_cand_rows}

        if not id_to_name:
             print("LỖI NGHIÊM TRỌNG: Không tìm thấy BẤT KỲ ứng viên nào (Node Person).")
             return

        for t in tasks:
            workload_hours = t.get('workloadHours', 1.0)
            team_size = t.get('team_size', 1)

            print('\n' + '=' * 60)
            print(f"Task {t['taskId']} | Workload: {workload_hours:.1f}h | team_size: {team_size}")

            data = get_task_requirements_and_candidates(t['taskId'], driver)
            requirements = data.get('requirements', [])
            candidates = data.get('candidates', [])

            if not requirements:
                print(f"⚠️ Task {t['taskId']} không có yêu cầu kỹ năng (REQUIRES). Bỏ qua.")
                continue
            if not candidates:
                print(f"⚠️ Không có candidate nào rảnh (available > 0) cho task này. Bỏ qua.")
                continue

            res = solve_team_optimization_milp(
                data, 
                team_size=team_size, 
                alpha=0.6, # Bạn có thể thay đổi giá trị này (ví dụ 0.4)
                max_skills_per_person=None 
            )

            # (MỚI) Chuẩn bị dữ liệu cho file JSON
            task_output = {
                'taskId': t['taskId'],
                'workloadHours': workload_hours,
                'team_size': team_size,
                'recommendations': {}
            }

            strategies = ['coverage_team', 'cost_effective_team', 'balanced_team']

            for k in strategies:
                v = res.get(k, {})
                status = v.get("status", "N/A")
                print(f'--- {k.upper().replace("_", " ")} ({status}) ---')
                
                if (status == "Optimal" or "Optimal (As" in status) and 'team_ids' in v:
                    team_ids = v['team_ids']
                    total_cost_per_hour = v['total_cost_per_hour']
                    total_task_cost = workload_hours * total_cost_per_hour
                    member_details = [f'{i} ({id_to_name.get(i, i)})' for i in team_ids]
                    
                    print(f'   Team: {", ".join(member_details)}')
                    print(f'   Score: {v["match_score"]}%')
                    print(f'   Total Task Cost: {total_task_cost:,.2f}$')
                    
                    # (MỚI) Thêm kết quả chuẩn vào dict
                    task_output['recommendations'][k] = {
                        "status": status,
                        "team_ids": team_ids,
                        "team_details": member_details,
                        "match_score": v["match_score"],
                        "total_cost_per_hour": total_cost_per_hour,
                        "total_task_cost": total_task_cost
                    }
                else:
                    print(f'   Status: {status}')
                    # (MỚI) Thêm kết quả lỗi/N/A vào dict
                    task_output['recommendations'][k] = {"status": status}
            
            # (MỚI) Thêm kết quả của task này vào dict tổng
            project_results[t['taskId']] = task_output
        
        # (MỚI) Sau khi vòng lặp 'for' kết thúc, lưu file JSON
        if project_results:
            json_filename = f'{project_id}_recommendations.json'
            try:
                # 'w' (write): ghi đè file cũ
                # encoding='utf-8': để lưu tiếng Việt
                # indent=4: để file JSON đẹp, dễ đọc
                with open(json_filename, 'w', encoding='utf-8') as f:
                    json.dump(project_results, f, ensure_ascii=False, indent=4)
                print(f"\n✅ Đã lưu kết quả đề xuất vào file: {json_filename}")
            except Exception as e:
                print(f"\n❌ Lỗi khi lưu file JSON: {e}")

    except Exception as e:
        print(f'Error: {e}')
        traceback.print_exc()
    finally:
        if driver:
            driver.close()
            print("\nĐã đóng kết nối Neo4j.")


if __name__ == '__main__':
    PROJECT = 'P009'
    main(PROJECT)
