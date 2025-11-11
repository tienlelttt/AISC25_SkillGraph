import pandas as pd
from neo4j import GraphDatabase
import os

# --- 1. CẤU HÌNH KẾT NỐI VÀ ĐƯỜNG DẪN ---

URI = "neo4j+s://3186d200.databases.neo4j.io"
USER = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________" 

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_PATHS = {
    "people": os.path.join(BASE_DIR, "people.csv"),
    "projects": os.path.join(BASE_DIR, "projects.csv"),
    "tasks": os.path.join(BASE_DIR, "tasks.csv"), 
    "skills": os.path.join(BASE_DIR, "skills.csv"),
    "has_skill": os.path.join(BASE_DIR, "rel_person_has_skill.csv"),
    "requires": os.path.join(BASE_DIR, "rel_task_requires_skill.csv"), 
    "worked_on": os.path.join(BASE_DIR, "rel_person_worked_on_task.csv"), 
    "contains_task": os.path.join(BASE_DIR, "rel_project_contains_task.csv"), 
    "equivalent": os.path.join(BASE_DIR, "rel_skill_is_equivalent.csv"),
} 

# --- 2. HÀM ĐỌC VÀ CHUẨN HÓA DỮ LIỆU ---

def normalize_skill_name(skill_series):
    if pd.api.types.is_string_dtype(skill_series):
        return skill_series.fillna('').str.strip().str.title()
    return skill_series

def read_and_normalize_data():
    print("Đang đọc 9 file CSV...")
    try:
        data = {name: pd.read_csv(path) for name, path in FILE_PATHS.items()}
    except FileNotFoundError as e:
        print(f"LỖI: Không tìm thấy file {e.filename}.")
        return None
    except Exception as e:
        print(f"LỖI khi đọc file: {e}")
        return None
        
    print("Đọc file thành công. Bắt đầu chuẩn hóa dữ liệu...")

    try:
        # Chuẩn hóa People
        df_people = data["people"]
        df_people['personId'] = df_people['personId'].str.strip()
        df_people['personName'] = df_people['personName'].str.strip()
        df_people['department'] = df_people['department'].str.strip()

        # Chuẩn hóa Tasks
        df_tasks = data["tasks"]
        df_tasks['taskId'] = df_tasks['taskId'].str.strip()
        df_tasks['status'] = df_tasks['status'].str.strip()

        # Chuẩn hóa Skills và Quan hệ Skill
        data["skills"]["skill_name"] = normalize_skill_name(data["skills"]["skill_name"])
        data["has_skill"]["skill_name"] = normalize_skill_name(data["has_skill"]["skill_name"])
        data["requires"]["skill_name"] = normalize_skill_name(data["requires"]["skill_name"])
        data["equivalent"]["skill_name_1"] = normalize_skill_name(data["equivalent"]["skill_name_1"])
        data["equivalent"]["skill_name_2"] = normalize_skill_name(data["equivalent"]["skill_name_2"])
        
        # Chuẩn hóa các ID quan trọng
        data["requires"]["taskId"] = data["requires"]["taskId"].str.strip() 
        data["worked_on"]["taskId"] = data["worked_on"]["taskId"].str.strip() 
        
        for df in data.values():
            # <<< ĐÃ SỬA LỖI: Sử dụng .where(pd.notna, None) để thay None một cách an toàn >>>
            # .fillna(value=None) có thể gây lỗi với phiên bản Pandas/Numpy cũ hơn.
            # Cách an toàn hơn để thay thế NaN/NA bằng None cho Neo4j:
            df[:] = df.where(pd.notna(df), None)

        print("Chuẩn hóa dữ liệu thành công.")
        return data

    except Exception as e:
        print(f"LỖI trong quá trình chuẩn hóa: {e}")
        return None

# --- 3. HÀM TẢI LÊN NEO4J (Giữ nguyên) ---
def create_constraints(driver):
    print("Đang tạo constraints (ràng buộc)...")
    with driver.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Person) REQUIRE p.personId IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (pr:Project) REQUIRE pr.projectId IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (t:Task) REQUIRE t.taskId IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:Skill) REQUIRE s.skill_name IS UNIQUE")
    print("Tạo constraints thành công.")

def load_nodes(driver, data):
    print("Đang tải các Nodes...")
    
    people_rows = data["people"].to_dict('records')
    project_rows = data["projects"].to_dict('records')
    task_rows = data["tasks"].to_dict('records')
    skill_rows = data["skills"].to_dict('records')

    with driver.session() as session:
        # Tải Person Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (p:Person {personId: row.personId})
        SET p.personName = row.personName,
            p.position = row.position,
            p.competencyLevels = row.competencyLevels,
            p.experienceYears = toInteger(row.experienceYears),
            p.costPerHour = toInteger(row.costPerHour),
            p.department = row.department,
            p.available = NULL
        """, rows=people_rows)
        
        # Tải Project Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (pr:Project {projectId: row.projectId})
        SET pr.projectName = row.projectName,
            pr.domain = row.domain,
            pr.pStartDate = date(row.pStartDate),
            pr.pEndDate = date(row.pEndDate)
        """, rows=project_rows)
        
        # Tải Task Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (t:Task {taskId: row.taskId})
        SET t.taskName = row.taskName,
            t.tStartDate = date(row.tStartDate),
            t.tEndDate = date(row.tEndDate),
            t.status = row.status,
            t.minTeamSize = toInteger(row.minTeamSize),
            t.budget = toInteger(row.budget),
            t.workloadHours = toFloat(row.workloadHours)
        """, rows=task_rows)
        
        # Tải Skill Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (s:Skill {skill_name: row.skill_name})
        SET s.skill_type = row.skill_type,
            s.detail_category = row.detail_category
        """, rows=skill_rows)
        
    print(f"Tải thành công: {len(people_rows)} Persons, {len(project_rows)} Projects, {len(task_rows)} Tasks, {len(skill_rows)} Skills.")

def load_relationships(driver, data):
    print("Đang tải các Relationships...")
    
    has_skill_rows = data["has_skill"].to_dict('records')
    requires_rows = data["requires"].to_dict('records')
    worked_on_rows = data["worked_on"].to_dict('records')
    contains_task_rows = data["contains_task"].to_dict('records')
    equivalent_rows = data["equivalent"].to_dict('records')

    with driver.session() as session:
        # 1. (Person)-[:HAS_SKILL]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (p:Person {personId: row.personId})
        MATCH (s:Skill {skill_name: row.skill_name})
        MERGE (p)-[r:HAS_SKILL]->(s)
        SET r.levelSkill = toFloat(row.levelSkill),
            r.lastUsedDate = date(row.lastUsedDate)
        """, rows=has_skill_rows)
        
        # 2. (Task)-[:REQUIRES]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (t:Task {taskId: row.taskId})
        MATCH (s:Skill {skill_name: row.skill_name})
        MERGE (t)-[r:REQUIRES]->(s)
        SET r.requiredLevel = toFloat(row.requiredLevel),
            r.priority = toInteger(row.priority)
        """, rows=requires_rows)
        
        # 3. (Person)-[:WORKED_ON]->(Task)
        session.run("""
        UNWIND $rows AS row
        MATCH (p:Person {personId: row.personId})
        MATCH (t:Task {taskId: row.taskId})
        MERGE (p)-[r:WORKED_ON]->(t)
        SET r.endDate = date(row.endDate),
            r.durationDays = toInteger(row.durationDays)
        """, rows=worked_on_rows)
        
        # 4. (Project)-[:CONTAINS_TASK]->(Task)
        session.run("""
        UNWIND $rows AS row
        MATCH (pr:Project {projectId: row.projectId})
        MATCH (t:Task {taskId: row.taskId})
        MERGE (pr)-[:CONTAIN_TASK]->(t)
        """, rows=contains_task_rows)
        
        # 5. (Skill)-[:IS_EQUIVALENT_TO]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (s1:Skill {skill_name: row.skill_name_1})
        MATCH (s2:Skill {skill_name: row.skill_name_2})
        MERGE (s1)-[r:IS_EQUIVALENT_TO]->(s2)
        SET r.equivalenceScore = toFloat(row.equivalenceScore)
        """, rows=equivalent_rows)
        
    print(f"Tải thành công 5 loại quan hệ.")

# --- 4. HÀM CHÍNH ĐỂ CHẠY ---

def main():
    data = read_and_normalize_data() 
    if data is None:
        return

    driver = None
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print("\nKết nối Neo4j thành công!")
        
        # XÓA DỮ LIỆU CŨ TRƯỚC KHI NẠP DỮ LIỆU MỚI
        print("Đang xóa dữ liệu cũ (DETACH DELETE)...")
        with driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        print("Đã xóa dữ liệu cũ.")
        
        create_constraints(driver)
        load_nodes(driver, data)
        load_relationships(driver, data)
        
        print("\n--- HOÀN THÀNH! ---")
        print("Dữ liệu demo đã được nạp thành công vào Neo4j.")
        
    except Exception as e:
        print(f"\nLỖI: Kết nối Neo4j hoặc quá trình tải lên thất bại: {e}")
        
    finally:
        if driver:
            driver.close()
            print("\nĐã đóng kết nối Neo4j.")

if __name__ == "__main__":
    main()