import pandas as pd
from neo4j import GraphDatabase
import os

# --- 1. CẤU HÌNH KẾT NỐI VÀ ĐƯỜNG DẪN ---

URI = "neo4j+s://3186d200.databases.neo4j.io"
USER = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________" # Thay mật khẩu của bạn vào đây

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_PATHS = {
    "people": os.path.join(BASE_DIR, "people.csv"),
    "projects": os.path.join(BASE_DIR, "projects.csv"),
    "skills": os.path.join(BASE_DIR, "skills.csv"),
    "has_skill": os.path.join(BASE_DIR, "rel_person_has_skill.csv"),
    "requires": os.path.join(BASE_DIR, "rel_project_requires_skill.csv"),
    "worked_on": os.path.join(BASE_DIR, "rel_person_worked_on.csv"),
    "equivalent": os.path.join(BASE_DIR, "rel_skill_is_equivalent.csv"),
}

# --- 2. HÀM ĐỌC VÀ CHUẨN HÓA DỮ LIỆU ---

def normalize_skill_name(skill_series):
    """Chuẩn hóa tên kỹ năng: xóa cách và viết hoa chữ đầu (Title Case)."""
    if pd.api.types.is_string_dtype(skill_series):
        return skill_series.str.strip().str.title()
    return skill_series

def read_and_normalize_data():
    """Đọc 7 file CSV, chuẩn hóa dữ liệu và trả về DataFrames."""
    print("Đang đọc 7 file CSV...")
    try:
        data = {name: pd.read_csv(path) for name, path in FILE_PATHS.items()}
    except FileNotFoundError as e:
        print(f"LỖI: Không tìm thấy file {e.filename}. Hãy đảm bảo 7 file CSV nằm cùng thư mục.")
        return None
    except Exception as e:
        print(f"LỖI khi đọc file: {e}")
        return None
        
    print("Đọc file thành công. Bắt đầu chuẩn hóa dữ liệu...")

    # <<< BƯỚC CHUẨN HÓA DỮ LIỆU >>>

    try:
        # 1. Chuẩn hóa People
        df_people = data["people"]
        df_people['personId'] = df_people['personId'].str.strip()
        df_people['personName'] = df_people['personName'].str.strip()
        df_people['position'] = df_people['position'].str.strip()
        df_people['competencyLevels'] = df_people['competencyLevels'].str.strip()
        df_people['department'] = df_people['department'].str.strip()

        # 2. Chuẩn hóa Projects
        df_projects = data["projects"]
        df_projects['projectId'] = df_projects['projectId'].str.strip()
        df_projects['projectName'] = df_projects['projectName'].str.strip()
        df_projects['domain'] = df_projects['domain'].str.strip()
        df_projects['status'] = df_projects['status'].str.strip()

        # 3. Chuẩn hóa Skills (CỰC KỲ QUAN TRỌNG)
        # Chuẩn hóa skill_name ở TẤT CẢ các file dùng nó
        data["skills"]["skill_name"] = normalize_skill_name(data["skills"]["skill_name"])
        data["has_skill"]["skill_name"] = normalize_skill_name(data["has_skill"]["skill_name"])
        data["requires"]["skill_name"] = normalize_skill_name(data["requires"]["skill_name"])
        data["equivalent"]["skill_name_1"] = normalize_skill_name(data["equivalent"]["skill_name_1"])
        data["equivalent"]["skill_name_2"] = normalize_skill_name(data["equivalent"]["skill_name_2"])
        
        # Chuẩn hóa các cột khác của Skill
        data["skills"]["skill_type"] = data["skills"]["skill_type"].str.strip()
        data["skills"]["detail_category"] = data["skills"]["detail_category"].str.strip()

        # 4. Chuẩn hóa các quan hệ khác
        data["has_skill"]["personId"] = data["has_skill"]["personId"].str.strip()
        data["requires"]["projectId"] = data["requires"]["projectId"].str.strip()
        data["requires"]["priority"] = data["requires"]["priority"].str.strip()
        data["worked_on"]["personId"] = data["worked_on"]["personId"].str.strip()
        data["worked_on"]["projectId"] = data["worked_on"]["projectId"].str.strip()
        
        # 5. Biến đổi NaN (Not a Number) thành None (NULL trong Neo4j)
        for df in data.values():
            df.fillna(value=pd.NA, inplace=True) # Dùng NA của pandas
            
        print("Chuẩn hóa dữ liệu thành công.")
        return data

    except Exception as e:
        print(f"LỖI trong quá trình chuẩn hóa: {e}")
        return None

# --- 3. HÀM TẢI LÊN NEO4J ---

def create_constraints(driver):
    """Tạo các ràng buộc UNIQUE để tối ưu tốc độ và tránh trùng lặp."""
    print("Đang tạo constraints (ràng buộc)...")
    with driver.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (p:Person) REQUIRE p.personId IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (pr:Project) REQUIRE pr.projectId IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (s:Skill) REQUIRE s.skill_name IS UNIQUE")
    print("Tạo constraints thành công.")

def load_nodes(driver, data):
    """Tải 3 loại Node (Person, Project, Skill)."""
    print("Đang tải các Nodes...")
    
    # Chuyển DataFrames thành list of dictionaries để gửi đi
    # .replace({pd.NA: None}) để Neo4j hiểu được giá trị NULL
    people_rows = data["people"].replace({pd.NA: None}).to_dict('records')
    project_rows = data["projects"].replace({pd.NA: None}).to_dict('records')
    skill_rows = data["skills"].replace({pd.NA: None}).to_dict('records')

    with driver.session() as session:
        # Tải Person Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (p:Person {personId: row.personId})
        SET p.personName = row.personName,
            p.position = row.position,
            p.competencyLevels = row.competencyLevels,
            p.experienceYears = row.experienceYears,
            p.costPerHour = row.costPerHour,
            p.department = row.department,
            p.available = row.available
        """, rows=people_rows)
        
        # Tải Project Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (pr:Project {projectId: row.projectId})
        SET pr.projectName = row.projectName,
            pr.domain = row.domain,
            pr.startDate = date(row.startDate),
            pr.endDate = date(row.endDate),
            pr.status = row.status,
            pr.minTeamSize = row.minTeamSize,
            pr.budget = row.budget
        """, rows=project_rows)
        
        # Tải Skill Nodes
        session.run("""
        UNWIND $rows AS row
        MERGE (s:Skill {skill_name: row.skill_name})
        SET s.skill_type = row.skill_type,
            s.detail_category = row.detail_category
        """, rows=skill_rows)
        
    print(f"Tải thành công: {len(people_rows)} Persons, {len(project_rows)} Projects, {len(skill_rows)} Skills.")

def load_relationships(driver, data):
    """Tải 4 loại quan hệ."""
    print("Đang tải các Relationships...")
    
    has_skill_rows = data["has_skill"].replace({pd.NA: None}).to_dict('records')
    requires_rows = data["requires"].replace({pd.NA: None}).to_dict('records')
    worked_on_rows = data["worked_on"].replace({pd.NA: None}).to_dict('records')
    equivalent_rows = data["equivalent"].replace({pd.NA: None}).to_dict('records')

    with driver.session() as session:
        # 1. (Person)-[:HAS_SKILL]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (p:Person {personId: row.personId})
        MATCH (s:Skill {skill_name: row.skill_name})
        MERGE (p)-[r:HAS_SKILL]->(s)
        SET r.levelSkill = row.levelSkill,
            r.lastUsedDate = date(row.lastUsedDate)
        """, rows=has_skill_rows)
        
        # 2. (Project)-[:REQUIRES]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (pr:Project {projectId: row.projectId})
        MATCH (s:Skill {skill_name: row.skill_name})
        MERGE (pr)-[r:REQUIRES]->(s)
        SET r.requiredLevel = row.requiredLevel,
            r.priority = row.priority
        """, rows=requires_rows)
        
        # 3. (Person)-[:WORKED_ON]->(Project)
        session.run("""
        UNWIND $rows AS row
        MATCH (p:Person {personId: row.personId})
        MATCH (pr:Project {projectId: row.projectId})
        MERGE (p)-[r:WORKED_ON]->(pr)
        SET r.endDate = date(row.endDate),
            r.durationDays = row.durationDays
        """, rows=worked_on_rows)
        
        # 4. (Skill)-[:IS_EQUIVALENT_TO]->(Skill)
        session.run("""
        UNWIND $rows AS row
        MATCH (s1:Skill {skill_name: row.skill_name_1})
        MATCH (s2:Skill {skill_name: row.skill_name_2})
        MERGE (s1)-[r:IS_EQUIVALENT_TO]->(s2)
        SET r.equivalenceScore = row.equivalenceScore
        """, rows=equivalent_rows)
        
    print("Tải thành công 4 loại quan hệ.")

# --- 4. HÀM CHÍNH ĐỂ CHẠY ---

def main():
    # <<< ĐÃ SỬA: Gọi hàm mới >>>
    data = read_and_normalize_data() 
    if data is None:
        return

    driver = None
    try:
        driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
        driver.verify_connectivity()
        print("\nKết nối Neo4j thành công!")
        
        create_constraints(driver)
        load_nodes(driver, data)
        load_relationships(driver, data)
        
        print("\n--- HOÀN THÀNH! ---")
        print("Dữ liệu demo cho SkillGraph đã được nạp (và chuẩn hóa) thành công vào Neo4j.")
        
    except Exception as e:
        print(f"\nLỖI: Không thể kết nối hoặc tải dữ liệu lên Neo4j.")
        print(f"Chi tiết lỗi: {e}")
        print("Hãy kiểm tra lại URI, USER, PASSWORD và đảm bảo CSDL Neo4j đang chạy.")
        
    finally:
        if driver:
            driver.close()
            print("\nĐã đóng kết nối Neo4j.")

if __name__ == "__main__":
    main()