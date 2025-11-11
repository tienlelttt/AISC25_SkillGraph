from neo4j import GraphDatabase
import sys
import logging

# -----------------------------------------------------------
# 1. CẤU HÌNH KẾT NỐI (Thông tin của bạn)
# -----------------------------------------------------------
URI = "neo4j+s://3186d200.databases.neo4j.io"
USERNAME = "neo4j"
PASSWORD = "riGhOwBP_1k2CZhsinX6bSyEA4vOIIx1ckBaZlteXOE" # Mật khẩu của bạn

# -----------------------------------------------------------
# 2. THUẬT TOÁN CYPHER (*** ĐÃ SỬA LỖI TÊN THUỘC TÍNH ***)
# -----------------------------------------------------------
CALCULATE_AVAILABILITY_QUERY = """
// 1. Tìm tất cả các node :Person
MATCH (p:Person)

// 2. Đếm số dự án "ĐANG CHẠY" (In-Progress)
OPTIONAL MATCH (p)-[r:WORKED_ON]->(pr:Project {status: 'In-Progress'})

// 3. Đếm số dự án đang dùng (Used_Slots)
WITH p, count(pr) AS usedSlots

// 4. Lấy "Sức chứa" (Total_Slots) bằng cách SUY LUẬN (INFER)
//    *** SỬA LỖI: Dùng p.competencyLevels thay vì p.level ***
WITH p, usedSlots,
    CASE
        WHEN p.competencyLevels IN ['Expert', 'Senior', 'Principal'] THEN 3
        WHEN p.competencyLevels = 'Middle' THEN 2
        WHEN p.competencyLevels IN ['Junior', 'Intern', 'Fresher'] THEN 1
        ELSE 1 // Mặc định
    END AS totalSlots

// 5. Tính toán % khả dụng
WITH p, usedSlots, totalSlots,
    CASE
        WHEN totalSlots <= 0 THEN 0.0
        ELSE ( (totalSlots - usedSlots) * 100.0 / totalSlots )
    END AS calculatedAvailability

// 6. Gán (SET) giá trị vào thuộc tính p.available
SET p.available =
    CASE
        WHEN calculatedAvailability < 0 THEN 0.0
        ELSE calculatedAvailability
    END

// Trả về kết quả để xem (tùy chọn)
RETURN
    p.personName AS TenNhanVien,
    p.competencyLevels AS CapBac, // *** SỬA LỖI: Dùng p.competencyLevels ***
    totalSlots AS TongSucChua,
    usedSlots AS DaDung,
    p.available AS PhanTramRanh
LIMIT 100;
"""

# -----------------------------------------------------------
# 3. HÀM THỰC THI (Đã sửa lỗi .consume())
# -----------------------------------------------------------

def _run_availability_transaction(tx):
    """
    Hàm này được gọi bên trong session.execute_write
    Nó chạy Cypher và trả về summary.
    """
    result = tx.run(CALCULATE_AVAILABILITY_QUERY)
    # .consume() chạy hết lệnh và trả về ResultSummary
    summary = result.consume()
    return summary

def update_all_person_availability():
    """
    Kết nối CSDL Neo4j và chạy thuật toán
    để cập nhật 'available' cho tất cả Person.
    """
    driver = None
    try:
        driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
        driver.verify_connectivity()
        print(f"--- Đã kết nối thành công tới {URI} ---")
        
        with driver.session(database="neo4j") as session:
            print("Đang chạy thuật toán tính 'available' cho tất cả nhân viên (Phiên bản đã sửa lỗi)...")
            
            summary = session.execute_write(_run_availability_transaction)
            
            print("\n--- HOÀN TẤT ---")
            print(f"Đã cập nhật thuộc tính 'available' cho {summary.counters.properties_set} nhân viên.")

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
    update_all_person_availability()