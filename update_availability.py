from neo4j import GraphDatabase, basic_auth
import sys
from datetime import date, datetime

# -----------------------------------------------------------
# 1. CẤU HÌNH KẾT NỐI (Giữ nguyên)
# -----------------------------------------------------------
URI = "neo4j+s://3186d200.databases.neo4j.io"
USERNAME = "neo4j"
PASSWORD = "REMOVED_PASSWORD___________________________" # Mật khẩu của bạn
DATABASE = "neo4j"

# -----------------------------------------------------------
# 2. THUẬT TOÁN (ĐÃ SỬA: Logic tính toán bằng Python)
# -----------------------------------------------------------

# BƯỚC 1: Câu Cypher CHỈ LẤY DỮ LIỆU THÔ
# Chúng ta không tính toán gì trong Cypher nữa
FETCH_DATA_QUERY = """
MATCH (p:Person)
OPTIONAL MATCH (p)-[r:WORKED_ON]->(t:Task)
WHERE t.status = 'In-Progress'
RETURN
    p.personId AS personId,
    p.capacity AS capacity,
    t.workloadHours AS workloadHours,
    t.tStartDate AS startDate,
    t.tEndDate AS endDate,
    t.taskId AS taskId // Lấy thêm taskId để debug
"""

# BƯỚC 4: Câu Cypher CHỈ CẬP NHẬT KẾT QUẢ
# $updates là một danh sách (list) được gửi từ Python
UPDATE_AVAILABILITY_QUERY = """
UNWIND $updates AS update
MATCH (p:Person {personId: update.pid})
SET p.available = update.avail
RETURN count(p) AS SoNguoiDuocCapNhat
"""

def calculate_availability_in_python(driver):
    """
    Hàm chính thực hiện logic:
    1. Lấy dữ liệu từ Neo4j.
    2. Tính toán "code tay" trong Python.
    3. Đẩy kết quả ngược lại Neo4j.
    """
    
    # --- BƯỚC 1: LẤY DỮ LIỆU THÔ ---
    print("...Đang lấy dữ liệu thô (Person và Task) từ Neo4j...")
    person_workloads = {}  # { 'P001': 15.0, 'P002': 40.0 }
    person_capacities = {} # { 'P001': 40.0, 'P002': 40.0 }
    
    with driver.session(database=DATABASE) as session:
        results = session.run(FETCH_DATA_QUERY)
        
        # Lặp qua TỪNG record (mỗi record là 1 cặp Person-Task)
        for record in results:
            pid = record["personId"]
            capacity = record["capacity"]
            workloadHours = record["workloadHours"]
            start_date_obj = record["startDate"] # Đây là đối tượng date của Python
            end_date_obj = record["endDate"]     # Đây là đối tượng date của Python
            
            # Lưu trữ capacity của mỗi người
            if pid not in person_capacities:
                 # Chuyển đổi capacity sang float, nếu null thì mặc định là 40.0
                person_capacities[pid] = float(capacity if capacity is not None else 40.0)

            # Khởi tạo workload cho person nếu chưa có
            if pid not in person_workloads:
                person_workloads[pid] = 0.0

            # Nếu person này không có task (workloadHours is None) thì bỏ qua
            if workloadHours is None or start_date_obj is None or end_date_obj is None:
                continue

            # --- BƯỚC 2: TÍNH TOÁN "CODE TAY" BẰNG PYTHON ---
            # Đây chính là logic bạn yêu cầu
            durationDays = 0.0
            if end_date_obj < start_date_obj:
                # Nếu dữ liệu sai (ngày kết thúc < ngày bắt đầu), tính là 1 ngày
                durationDays = 1.0
            else:
                # PHÉP TÍNH PYTHON: (ngày cuối - ngày đầu).days + 1
                durationDays = (end_date_obj - start_date_obj).days + 1.0
            
            # In ra phép tính của T00004 để bạn kiểm tra
            if record["taskId"] == 'T00004':
                print(f"\n--- DEBUG (T00004) ---")
                print(f"   Python tính toán Task T00004:")
                print(f"   End Date: {end_date_obj}")
                print(f"   Start Date: {start_date_obj}")
                print(f"   Số ngày (Days + 1): {durationDays}")
                print(f"-----------------------\n")

            # --- BƯỚC 3: TÍNH TOÁN WORKLOAD ---
            if durationDays > 0:
                weeklyWorkloadPerTask = (float(workloadHours) / (durationDays / 7.0))
                # Cộng dồn workload cho person này
                person_workloads[pid] += weeklyWorkloadPerTask

        # --- BƯỚC 3 (Tiếp theo): TÍNH TOÁN AVAILABILITY ---
        print("...Đã tính xong workload, đang tính % availability...")
        updates_to_push = [] # Danh sách để đẩy ngược lên Neo4j
        
        for pid, total_workload in person_workloads.items():
            capacity = person_capacities.get(pid, 40.0) # Lấy capacity, nếu không có thì 40
            
            calculatedAvailability = 0.0
            if capacity <= 0:
                calculatedAvailability = 0.0
            else:
                calculatedAvailability = ((capacity - total_workload) * 100.0 / capacity)
                
            # Chuẩn hóa (Clamping)
            if calculatedAvailability < 0:
                final_avail = 0.0
            elif calculatedAvailability > 100:
                final_avail = 100.0
            else:
                # Làm tròn 2 chữ số
                final_avail = round(calculatedAvailability, 2)
            
            # Thêm vào danh sách chờ cập nhật
            updates_to_push.append({'pid': pid, 'avail': final_avail})

        # --- BƯỚC 4: ĐẨY NGƯỢC LÊN NEO4J ---
        print(f"...Đang cập nhật 'available' cho {len(updates_to_push)} nhân viên...")
        summary = session.run(UPDATE_AVAILABILITY_QUERY, updates=updates_to_push).consume()
        print(f"Đã cập nhật thành công {summary.counters.properties_set} thuộc tính.")

# -----------------------------------------------------------
# 3. HÀM THỰC THI (Đã sửa lại để gọi hàm Python)
# -----------------------------------------------------------

def update_all_person_availability():
    driver = None
    try:
        driver = GraphDatabase.driver(URI, auth=basic_auth(USERNAME, PASSWORD))
        driver.verify_connectivity()
        print(f"--- Đã kết nối thành công tới {URI} ---")
        
        # Gọi hàm chính
        calculate_availability_in_python(driver)
        
        print("\n--- HOÀN TẤT (Logic Python) ---")

    except Exception as e:
        print("\n--- LỖI KẾT NỐI hoặc LỖI LOGIC PYTHON ---", file=sys.stderr)
        if "AuthenticationRateLimit" in str(e):
            print("Lỗi: Sai mật khẩu hoặc vượt quá số lần thử.", file=sys.stderr)
        else:
            print(f"Chi tiết lỗi: {e}", file=sys.stderr)
    
    finally:
        if driver:
            driver.close()
            print("\n--- Đã đóng kết nối ---")

# -----------------------------------------------------------
# 4. CHẠY SCRIPT
# -----------------------------------------------------------
if __name__ == "__main__":
    update_all_person_availability()