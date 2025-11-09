from neo4j import GraphDatabase
from collections import defaultdict

class SkillGraphAnalyzer:

    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        print("--- Successfully connected to Neo4j ---")

    def close(self):
        self.driver.close()
        print("--- Neo4j connection closed ---")

    # --- HAM MOI: LAY TAT CA NHAN VIEN ---
    def get_all_employees(self):
        """
        Ham nay lay danh sach tat ca nhan vien (ID va Ten) tu database.
        """
        query = """
        MATCH (p:Person) 
        RETURN p.personId AS personId, p.personName AS personName 
        ORDER BY p.personName
        """
        with self.driver.session() as session:
            results = session.run(query)
            return [record.data() for record in results]

    # --- CASE 1: DE XUAT DUA THEO DU AN DA "CHOT" (PLANNING) ---
    def get_gaps_for_planning_projects(self, person_id):
        """
        Ham nay tim cac ky nang can hoc cho cac du an "Planning"
        ma nhan vien da duoc phan cong.
        
        *** LOGIC DA DUOC SUA LAI ***
        Chi tim nhung ky nang ma nhan vien DA CO (HAS_SKILL)
        nhung co level thap hon yeu cau.
        """
        query = """
        MATCH (p:Person {personId: $person_id})
        MATCH (p)-[:WORKED_ON]->(proj:Project)
        WHERE proj.status = 'Planning'
        
        MATCH (proj)-[r:REQUIRES]->(s:Skill)
        
        // --- THAY DOI QUAN TRONG ---
        // Dung MATCH thay vi OPTIONAL MATCH
        // De dam bao nhan vien da CO ky nang nay (level > 0)
        MATCH (p)-[h:HAS_SKILL]->(s)
        
        WITH proj.projectName AS projectName, 
             s.skill_name AS skillName, 
             r.requiredLevel AS requiredLevel,
             h.levelSkill AS personLevel // Lay truc tiep, khong can COALESCE
        
        // Loc ra noi personLevel < requiredLevel
        WHERE personLevel < requiredLevel
        
        RETURN projectName, 
               skillName, 
               personLevel, 
               requiredLevel,
               (requiredLevel - personLevel) AS gapToFill
        ORDER BY projectName, gapToFill DESC
        """
        with self.driver.session() as session:
            results = session.run(query, person_id=person_id)
            return [record.data() for record in results]

    # --- CASE 2: DE XUAT TANG CO HOI (LOGIC XEP HANG 3 CAP) ---
    def get_strategic_recommendations(self, person_id):
        """
        Ham nay lay de xuat chien luoc (Case 2)
        Toan bo logic xep hang se duoc thuc hien bang Python.
        """
        
        # Buoc A (Neo4j): Lay du lieu tho (cac ky nang duoc yeu cau va budget)
        query_A = """
        MATCH (proj:Project)-[r:REQUIRES]->(s:Skill)
        WHERE proj.status = 'Planning' OR proj.status = 'In-Progress'
        RETURN s.skill_name AS skillName, proj.budget AS budget
        """
        
        # Buoc B (Neo4j): Lay ky nang nhan vien da co (va ky nang tuong duong)
        query_B = """
        MATCH (p:Person {personId: $person_id})
        MATCH (p)-[:HAS_SKILL]->(s_own:Skill)
        OPTIONAL MATCH (s_own)-[:IS_EQUIVALENT_TO]-(s_equiv:Skill)
        WITH p, collect(s_own.skill_name) AS ownSkills, collect(s_equiv.skill_name) AS equivSkills
        RETURN ownSkills + equivSkills AS skills_to_exclude
        """

        with self.driver.session() as session:
            results_A = session.run(query_A)
            results_B = session.run(query_B, person_id=person_id)
            
            skills_to_exclude = set()
            record_B = results_B.single()
            if record_B and record_B["skills_to_exclude"]:
                skills_to_exclude.update(record_B["skills_to_exclude"])

            skill_data = defaultdict(lambda: {"frequency": 0, "total_budget": 0})
            
            for record in results_A:
                skill = record["skillName"]
                budget = record["budget"] if record["budget"] else 0
                
                if skill not in skills_to_exclude:
                    skill_data[skill]["frequency"] += 1
                    skill_data[skill]["total_budget"] += budget
            
            ranked_list = []
            for skill, data in skill_data.items():
                ranked_list.append({
                    "skillName": skill,
                    "frequency": data["frequency"],
                    "total_budget": data["total_budget"]
                })

            ranked_list.sort(
                key=lambda x: (
                    x["frequency"], 
                    x["total_budget"]
                ), 
                reverse=True
            )
            
            return ranked_list

    def generate_full_notification(self, person_id, person_name):
        """
        Ham chinh, tao thong bao GOM ca 2 truong hop
        *** DA DICH SANG TIENG ANH ***
        """
        print(f"======================================================")
        print(f"--- Skill Development Report for: {person_name} (ID: {person_id}) ---")
        print(f"======================================================")
        
        # --- Chay Phan 1: Du an "Planning" ---
        print("\nPART 1: REQUIRED SKILLS FOR YOUR ASSIGNED PROJECTS\n")
        gaps = self.get_gaps_for_planning_projects(person_id)
        
        if not gaps:
            print("Excellent! Your skills meet all requirements for your upcoming 'Planning' projects.")
        else:
            print("To best prepare for your upcoming 'Planning' projects, the system recommends you improve the following skills:\n")
            current_project = ""
            for gap in gaps:
                if gap['projectName'] != current_project:
                    current_project = gap['projectName']
                    print(f"PROJECT (PLANNING): '{current_project}'")
                
                print(f"  - Skill: {gap['skillName']}")
                print(f"    - Project Requirement: Level {gap['requiredLevel']}")
                print(f"    - Your Current Level: Level {gap['personLevel']}")
                print(f"    Recommendation: You should level up by {gap['gapToFill']} level(s) to meet the project standard.\n")
        
        
        # --- Chay Phan 2: De xuat chien luoc ---
        print("\n------------------------------------------------------")
        print("\nPART 2: STRATEGIC RECOMMENDATIONS (TO INCREASE OPPORTUNITIES)\n")
        
        recommendations = self.get_strategic_recommendations(person_id)
        
        if not recommendations:
            print("Your skills are well-aligned with most of the company's active projects.")
        else:
            top_n = 5
            print(f"This is the top {top_n} list of skills you should learn to increase your opportunities for other projects:\n")
            
            for i, skill in enumerate(recommendations[:top_n]):
                print(f"  {i+1}. {skill['skillName']}")
            
            print("\n(Note: This list is ranked by project Frequency and total Budget value)")

        print("\n======================================================\n")


# --- PHAN THUC THI (MAIN) - DA DUOC NANG CAP ---
if __name__ == "__main__":
    
    # *** THAY MAT KHAU MOI CUA BAN VAO DAY ***
    NEO4J_URI = "neo4j+s://3186d200.databases.neo4j.io"
    NEO4J_USER = "neo4j"
    NEO4J_PASSWORD = "REMOVED_PASSWORD___________________________"  # !!! QUAN TRONG: THAY MAT KHAU MOI VAO DAY !!!
    
    # Tao mot doi tuong tu class
    analyzer = SkillGraphAnalyzer(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)
    
    # --- BUOC 1: LAY TAT CA NHAN VIEN ---
    try:
        print("\n--- Fetching all employees list... ---")
        all_employees = analyzer.get_all_employees()
        print(f"--- Found {len(all_employees)} employees. Starting analysis... ---")

        # --- BUOC 2: LAP QUA TUNG NHAN VIEN VA TAO THONG BAO ---
        if not all_employees:
            print("!!! NO EMPLOYEES FOUND IN DATABASE !!!")
        else:
            for employee in all_employees:
                employee_id = employee.get('personId')
                employee_name = employee.get('personName')
                
                if not employee_id or not employee_name:
                    print(f"!!! Warning: Skipping an employee due to missing personId or personName !!!")
                    continue
                    
                analyzer.generate_full_notification(employee_id, employee_name)
                
        print("\n--- COMPLETED ANALYSIS FOR ALL EMPLOYEES ---")

    except Exception as e:
        print(f"\n!!! A CRITICAL ERROR OCCURRED !!!")
        print(f"ERROR: {e}")
        print("Please check your NEO4J_PASSWORD, network connection, or database status.")
        
    finally:
        # Luon luon dong ket noi
        analyzer.close()