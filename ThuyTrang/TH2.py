from neo4j import GraphDatabase
from collections import defaultdict
import sys
import math

class StrategicRecommender:

    def __init__(self, uri, user, password):
        try:
            self.driver = GraphDatabase.driver(uri, auth=(user, password))
            self.driver.verify_connectivity()
            print("--- Successfully connected (StrategicRecommender) ---")
        except Exception as e:
            print(f"[ERROR] Neo4j connection failed: {e}", file=sys.stderr)
            self.driver = None

    def close(self):
        if self.driver:
            self.driver.close()
            print("\n--- Neo4j connection closed (StrategicRecommender) ---")
    
    def get_all_employees(self):
        """
        Lay danh sach tat ca nhan vien (ID va Ten)
        """
        if not self.driver:
            return []
            
        query = """
        MATCH (p:Person) 
        WHERE p.personId IS NOT NULL AND p.personName IS NOT NULL
        RETURN p.personId AS personId, p.personName AS personName 
        ORDER BY p.personName
        """
        with self.driver.session() as session:
            results = session.run(query)
            employee_list = []
            for record in results:
                data = record.data()
                if data.get('personId') and data.get('personName'):
                    employee_list.append(data)
                else:
                    print(f"!!! Warning: Skipping an employee node due to missing personId or personName (Node ID: {record.element_id}) !!!")
            return employee_list

    def get_strategic_recommendations(self, person_id):
        """
        Lay de xuat chien luoc (Case 2 - LOGIC "HYBRID" MOI)
        Xep hang 3 cap bang Python (Tan suat > Gap > Lien quan)
        """
        
        # Lay tat ca ky nang duoc yeu cau tu TASK
        query_A = """
        MATCH (task:Task)-[r:REQUIRES]->(skill:Skill) 
        WHERE task.status = 'Planning' OR task.status = 'In-Progress' 
        RETURN skill.skill_name AS skillName, r.requiredLevel AS requiredLevel
        """
        
        # Lay level ky nang hien tai cua nhan vien
        query_B = """
        MATCH (p:Person {personId: $person_id})-[h:HAS_SKILL]->(s:Skill)
        RETURN s.skill_name AS skillName, h.levelSkill AS currentLevel
        """
        
        # Lay ky nang LIEN QUAN (de xep hang uu tien)
        query_C = """
        MATCH (p:Person {personId: $person_id})-[:HAS_SKILL]->(s_own:Skill)
        MATCH (s_own)-[r_eq:IS_EQUIVALENT_TO]-(s_equiv:Skill) 
        RETURN collect(DISTINCT s_equiv.skill_name) AS relatedSkills
        """

        with self.driver.session() as session:
            try:
                results_A = session.run(query_A)
                results_B = session.run(query_B, person_id=person_id)
                results_C = session.run(query_C, person_id=person_id)
            except Exception as e:
                print(f"[ERROR] Query failed for person {person_id}. Check schema.")
                print(f"Details: {e}", file=sys.stderr)
                return [] 


            # --- Logic Python de loc va xep hang ---
            
            person_skill_levels = {r['skillName']: r['currentLevel'] for r in results_B}
            
            related_skills = set()
            record_C = results_C.single()
            if record_C and record_C["relatedSkills"]:
                related_skills.update(record_C["relatedSkills"])

            skill_data = defaultdict(lambda: {"frequency": 0, "min_gap": float('inf')})
            
            for record in results_A:
                skill = record["skillName"]
                if not skill: 
                    continue
                
                reqLevel = record["requiredLevel"] if record["requiredLevel"] else 0.0
                currentLevel = person_skill_levels.get(skill, 0.0)
                
                if currentLevel < reqLevel:
                    gap = reqLevel - currentLevel
                    skill_data[skill]["frequency"] += 1
                    
                    if gap < skill_data[skill]["min_gap"]:
                        skill_data[skill]["min_gap"] = gap
            
            ranked_list = []
            for skill, data in skill_data.items():
                ranked_list.append({
                    "skillName": skill,
                    "frequency": data["frequency"],
                    "min_gap": data["min_gap"],
                    "is_related": 1 if skill in related_skills else 0 
                })

            ranked_list.sort(
                key=lambda x: (
                    x["frequency"],     
                    -x["min_gap"],      
                    x["is_related"]     
                ), 
                reverse=True 
            )
            
            return ranked_list

    def generate_strategic_report(self, person_id, person_name):
        """
        Tao thong bao cho Case 2
        *** DA CAP NHAT LOGIC IN (PRINT) ***
        """
        print(f"======================================================")
        print(f"--- PART 2 Report for: {person_name} (ID: {person_id}) ---")
        print(f"======================================================")
        
        recommendations = self.get_strategic_recommendations(person_id)
        
        if not recommendations:
            print("Your skills are well-aligned with most of the company's active tasks.")
        else:
            top_n = 5
            print(f"This is the top {top_n} list of skills you should learn to increase your opportunities for other tasks:\n")
            
            # In ra ca Tan suat (Frequency) va Gap
            for i, skill_data in enumerate(recommendations[:top_n]):
                skill_name = skill_data['skillName']
                frequency = skill_data['frequency']
                min_gap = skill_data['min_gap']
                
                print(f"  {i+1}. {skill_name} (Frequency: {frequency}, Min Gap: {min_gap:.1f})")
            
            print("\n(Note: This list is ranked by Task Frequency, Skill Gap, and Skill Relation)")

        print("\n======================================================\n")


# --- PHAN THUC THI CHINH (MAIN) ---
if __name__ == "__main__":
    
    NEO4J_URI = "neo4j+s://3186d200.databases.neo4j.io"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "REMOVED_PASSWORD___________________________"
    
    recommender = StrategicRecommender(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    try:
        if recommender.driver:
            print("\n--- Fetching all employees list... ---")
            all_employees = recommender.get_all_employees()
            print(f"--- Found {len(all_employees)} valid employees. Starting Part 2 analysis... ---")

            if not all_employees:
                print("!!! NO valid employees (with personId and personName) FOUND IN DATABASE !!!")
            else:
                for employee in all_employees:
                    recommender.generate_strategic_report(employee['personId'], employee['personName'])
                    
            print("\n--- COMPLETED PART 2 ANALYSIS ---")

    except Exception as e:
        print(f"\n!!! A CRITICAL ERROR OCCURRED !!!")
        print(f"ERROR: {e}", file=sys.stderr)
        
    finally:
        if 'recommender' in locals() and recommender.driver:
            recommender.close()