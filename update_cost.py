from neo4j import GraphDatabase
import sys
import logging

# -----------------------------------------------------------
# 1. CẤU HÌNH KẾT NỐI (Thông tin của bạn)
# -----------------------------------------------------------
URI = "neo4j+s://3186d200.databases.neo4j.io"
USERNAME = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________" # Mật khẩu của bạn

# -----------------------------------------------------------
# 2. THUẬT TOÁN CYPHER (*** ĐÃ SỬA LỖI TÊN THUỘC TÍNH ***)
# -----------------------------------------------------------
CALCULATE_COST_QUERY = """
// 1. Tìm tất cả các node :Person
MATCH (p:Person)

// 2. Gán "Chính sách Lương" (Base_Rate) dựa trên 6 phòng ban cố định
WITH p,
    CASE p.department
        WHEN 'Data Science' THEN 30.0
        WHEN 'Platform Engineering' THEN 27.0
        WHEN 'Backend Team' THEN 27.0  // Giả định Backend Team = Platform
        WHEN 'Frontend Team' THEN 25.0
        WHEN 'Management' THEN 28.0
        WHEN 'QA' THEN 20.0
        ELSE 20.0 // Mặc định
    END AS baseRate

// 3. Lấy Thưởng Cấp bậc (Level_Bonus)
//    *** SỬA LỖI: Dùng p.competencyLevels thay vì p.level ***
WITH p, baseRate,
    CASE p.competencyLevels 
        WHEN 'Expert' THEN 40.0
        WHEN 'Principal' THEN 35.0
        WHEN 'Senior' THEN 25.0
        WHEN 'Middle' THEN 10.0 
        WHEN 'Junior' THEN 5.0
        ELSE 0.0 // Gán 0.0 cho 'Intern / Fresher'
    END AS levelBonus

// 4. Lấy Thưởng Thâm niên (Exp_Bonus) (VD: $1.5 cho mỗi năm)
WITH p, baseRate, levelBonus,
     (p.experienceYears * 1.5) AS experienceBonus

// 5. Tính toán và GÁN (SET) chi phí cuối cùng vào node
SET p.costPerHour = baseRate + levelBonus + experienceBonus

RETURN
    p.personName AS TenNhanVien,
    p.competencyLevels AS CapBac, // *** SỬA LỖI: Dùng p.competencyLevels ***
    p.costPerHour AS ChiPhiMoiGio
LIMIT 100;
"""

# -----------------------------------------------------------
# 3. HÀM THỰC THI (Dùng .consume())
# -----------------------------------------------------------

def _run_cost_transaction(tx):
    """
    Hàm này được gọi bên trong session.execute_write
    Nó chạy Cypher và trả về summary.
    """
    result = tx.run(CALCULATE_COST_QUERY)
    # .consume() chạy hết lệnh và trả về ResultSummary
    summary = result.consume()
    return summary

def update_all_person_cost():
    """
    Kết nối CSDL Neo4j và chạy thuật toán
    để cập nhật 'costPerHour' cho tất cả Person.
    """
    driver = None
    try:
        driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        driver.verify_connectivity()
        print(f"--- Đã kết nối thành công tới {URI} ---")
        
        with driver.session(database="neo4j") as session:
            print("Đang chạy thuật toán tính 'costPerHour' cho tất cả nhân viên...")
            
            summary = session.execute_write(_run_cost_transaction)
            
            print("\n--- HOÀN TẤT ---")
            print(f"Đã cập nhật thuộc tính 'costPerHour' cho {summary.counters.properties_set} nhân viên.")

    except Exception as e:
        print("\n--- LỖI KẾT NỐI hoặc LỖI CYPHER ---", file=sys.stderr)
        if "AuthenticationRateLimit" in str(e):
            print("Lỗi: Sai mật khẩu hoặc vượt quá số lần thử.", file=sys.stderr)
        elif "ServiceUnavailable" in str(e) or "CannotResolve" in str(e):
             print(f"Lỗi: Không thể kết nối tới CSDL. Kiểm tra lại URI: {URI}", file=sys.stderr)
        else:
            print(f"Chi tiết lỗi: {e}", file=sys.stderr)
        print("Vui lòng kiểm tra lại URI và PASSWORD.", file=sys.stderr)
    
    finally:
        if driver:
            driver.close()

# -----------------------------------------------------------
# 4. CHẠY SCRIPT
# -----------------------------------------------------------
if __name__ == "__main__":
    update_all_person_cost()