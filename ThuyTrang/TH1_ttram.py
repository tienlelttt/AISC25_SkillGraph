# file: part1_task_analyzer.py
import json
from neo4j import GraphDatabase
import sys
import os
import math 

class TaskSkillAnalyzer:

    def __init__(self, uri, user, password):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            self.driver.verify_connectivity()
            print("--- Successfully connected (TaskSkillAnalyzer) ---")
        except Exception as e:
            print(f"[ERROR] Neo4j connection failed: {e}", file=sys.stderr)
            self.driver = None

        # Load file JSON (khoahoc.json) de de xuat khoa hoc
        json_path = os.path.join(os.path.dirname(__file__), "khoahoc.json") 
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                self.course_data = json.load(f)
            print("--- Loaded khoahoc.json successfully ---") 
        except Exception as e:
            print(f"[ERROR] Cannot load khoahoc.json: {e}", file=sys.stderr) 
            self.course_data = {}

    def close(self):
        if self.driver:
            self.driver.close()
            print("\n--- Neo4j connection closed (TaskSkillAnalyzer) ---")

    def get_report_for_team(self, team_assignments):
        """
        Ham nay chi phan tich mot danh sach assignments (personId, taskId)
        va tra ve danh sach ket qua.
        
        *** LUU Y: HAM NAY KHONG IN GI CA, CHI TRA VE DATA ***
        """
        if not self.driver or not team_assignments:
            return []
            
        # Cau truy van "chi doc" su dung UNWIND
        query = """
        // 1. "Bom" danh sach assignments (Python) vao Cypher
        UNWIND $assignments AS assignment
        
        // 2. Tim cac node THAT (Person, Task) tuong ung voi ID
        MATCH (person:Person {personId: assignment.personId})
        MATCH (task:Task {taskId: assignment.taskId})
        
        // 3. Tim Skill Gap
        MATCH (task)-[r:REQUIRES]->(skill:Skill)
        MATCH (person)-[h:HAS_SKILL]->(skill)
        WHERE h.levelSkill < r.requiredLevel AND h.levelSkill > 0
        
        // 4. Tim Mentor
        OPTIONAL MATCH (mentor:Person)-[mh:HAS_SKILL]->(skill)
        WHERE mentor.personId <> person.personId AND mh.levelSkill >= r.requiredLevel
        
        // 5. Tra ve ket qua
        RETURN 
            // Tra ve ID de in ra
            task.taskId AS taskId, 
            task.taskName AS taskName, 
            person.personName AS personName, 
            person.personId AS personId,
            skill.skill_name AS skillName, 
            h.levelSkill AS currentLevel, 
            r.requiredLevel AS reqLevel,
            collect(DISTINCT {
                name: mentor.personName, 
                id: mentor.personId, 
                gmail: mentor.gmail, 
                level: mh.levelSkill
            })[..5] AS mentors 
        ORDER BY 
            taskName, personName, skillName
        """
        
        with self.driver.session() as session:
            try:
                # Truyen danh sach vao query qua tham so "assignments"
                results = list(session.run(query, assignments=team_assignments)) 
                return results
            except Exception as e:
                print(f"\n[ERROR] Query failed. Check your Schema.")
                print(f"Details: {e}", file=sys.stderr)
                return []


    def print_beautiful_report(self, gaps_results):
        """
        Ham nay nhan ket qua tu get_report_for_team va IN ra cho dep
        """
        if not gaps_results:
            print("    No skill gaps found for this team (all members meet criteria > 0).")
            return

        current_task_person = ""
        for record in gaps_results:
            # Lay them thong tin tu ket qua truy van
            taskName = record["taskName"]
            taskId = record["taskId"]
            personName = record['personName']
            personId = record['personId']
            skillName = record['skillName']
            
            currentLevel_float = float(record["currentLevel"])
            reqLevel_float = float(record["reqLevel"])

            currentLevel_int = int(math.floor(currentLevel_float))
            reqLevel_int = int(math.ceil(reqLevel_float))       
            
            mentors = record["mentors"]
            
            # Tao key duy nhat de gop skill gap theo tung nguoi/task
            task_person_key = f"{taskId}-{personId}"
            if task_person_key != current_task_person:
                print(f"\n  Task: {taskName} (ID: {taskId})")
                print(f"    Assigned to: {personName} (ID: {personId})")
                current_task_person = task_person_key
            
            print(f"    - {skillName}: Current level {currentLevel_float:.1f} < Required level {reqLevel_float:.1f}")

            # COURSE RECOMMENDATION (Lay tu khoahoc.json)
            if skillName in self.course_data:
                courses = self.course_data[skillName]
                path_courses = []
                
                for l in range(currentLevel_int + 1, reqLevel_int + 1):
                    level_key = str(l) 
                    if level_key in courses:
                        path_courses.append((level_key, courses[level_key]))
                    else:
                        path_courses.append((level_key, f"No course found for Level {level_key}"))

                if path_courses:
                    print(f"      → To bridge the gap from Level {currentLevel_float:.1f} to {reqLevel_float:.1f}, you should learn in sequence:")
                    for lvl, course_name in path_courses:
                        print(f"        - Level {lvl}: {course_name}")
                else:
                    print(f"      → No course path found for levels {currentLevel_int + 1} to {reqLevel_int} for this skill.")
            else:
                print(f"      → Skill '{skillName}' not found in khoahoc.json.")

            # De xuat Mentor (Giu nguyen)
            if mentors and any(m['name'] is not None for m in mentors):
                print("      Suggested mentors (up to 5):")
                sorted_mentors = sorted(mentors, key=lambda m: m.get('level', 0), reverse=True)
                for idx, m in enumerate(sorted_mentors, 1):
                    print(f"        {idx}. {m['name']} ({m['id']}) - {m['gmail']} — Skill {skillName}: Level {m['level']}")
            else:
                print("      Suggested mentors (up to 5):")
                print("        No qualified mentors found for this skill.")
            
            print("") 


# --- PHAN THUC THI CHINH (MAIN) ---
if __name__ == "__main__":
    
    NEO4J_URI = "neo4j+s://3186d200.databases.neo4j.io"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "REMOVED_PASSWORD___________________________" 
    
    print("--- RUNNING PART 1: TASK & MENTOR ANALYZER ---")
    analyzer = TaskSkillAnalyzer(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    try:
        if analyzer.driver:
            
            # --- DOC DU LIEU DAU VAO TU FILE "Match_team.json" ---
            matched_teams_input = []
            json_input_file = "Match_team.json" # <--- TEN FILE MOI
            try:
                with open(json_input_file, "r", encoding="utf-8") as f:
                    matched_teams_input = json.load(f)
                print(f"--- (Part 1) Da doc {len(matched_teams_input)} project(s) tu {json_input_file} ---")
            except FileNotFoundError:
                print(f"[ERROR Part 1] Khong tim thay file '{json_input_file}'!")
            except json.JSONDecodeError:
                print(f"[ERROR Part 1] File '{json_input_file}' bi loi. Khong phai file JSON.")

            # --- LOGIC MOI: LAP QUA TUNG PROJECT, TUNG TEAM ---
            if matched_teams_input:
                for project_data in matched_teams_input:
                    # Lay thong tin Project tu JSON
                    project_name = project_data.get("projectName", "Unknown Project")
                    project_id = project_data.get("projectId", "N/A")
                    
                    print(f"\n\n======================================================")
                    print(f"=== Analyzing Project: {project_name} (ID: {project_id}) ===")
                    print(f"======================================================")
                    
                    teams = project_data.get("recommended_teams", [])
                    if not teams:
                        print("No recommended teams found for this project.")
                        continue
                        
                    for team in teams:
                        team_name = team.get("team_name", f"Rank {team.get('rank', 'N/A')}")
                        assignments = team.get("assignments", []) # Day la list [{'personId': ..., 'taskId': ...}]
                        
                        print(f"\n--- Analyzing: {team_name} ---")
                        
                        # 1. Goi ham phan tich (chi lay data)
                        gaps_data = analyzer.get_report_for_team(assignments)
                        
                        # 2. Goi ham in an (de in ra cho dep)
                        analyzer.print_beautiful_report(gaps_data)
                
                print("\n--- Part 1 Report Finished ---")
            
            else:
                print("--- No data in JSON file to analyze. ---")
    
    except Exception as e:
        print(f"\n!!! A CRITICAL ERROR OCCURRED !!!")
        print(f"ERROR: {e}", file=sys.stderr)
        
    finally:
        if 'analyzer' in locals() and analyzer.driver:
            analyzer.close()