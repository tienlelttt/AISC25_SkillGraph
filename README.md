<p align="center">
  <a href="https://www.uit.edu.vn/" title="Trường Đại học Công nghệ Thông tin">
    <img src="https://i.imgur.com/WmMnSRt.png" alt="Trường Đại học Công nghệ Thông tin | University of Information Technology">
  </a>
</p>

# SkillGraph

## Giới thiệu cuộc thi AISC

**Advanced Information Systems Contest 2025 (AISC’25)** là cuộc thi học thuật do Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin (ĐHQG TP.HCM) tổ chức. Cuộc thi tạo cơ hội để sinh viên vận dụng kiến thức về hệ thống thông tin, khoa học dữ liệu và AI vào các bài toán thực tế của doanh nghiệp.

- **Data Driven Business.** Khai thác dữ liệu để hiểu vấn đề và hỗ trợ quyết định kinh doanh.
- **Digital Business Ideas.** Đề xuất ý tưởng ứng dụng công nghệ số để giải quyết nhu cầu của doanh nghiệp.

## Giới thiệu đề tài

**SkillGraph** là đề tài của nhóm T.REX tại AISC’25 về phân tích kỹ năng và phân bổ nhân sự IT. Khi hồ sơ năng lực chỉ được cập nhật định kỳ, quản lý dự án (PM) khó đánh giá ai đáp ứng yêu cầu kỹ năng, còn thời gian nhận việc và có chi phí phù hợp.

SkillGraph dùng đồ thị tri thức để liên kết nhân viên, kỹ năng, dự án và công việc. PM có thể khai thác dữ liệu này để so sánh các phương án lập đội. Nhân viên có **CV Sống** để theo dõi năng lực và quá trình phát triển qua kết quả công việc và chứng chỉ đã được duyệt.

- **Chuẩn hóa kỹ năng.** Gemini gợi ý kỹ năng từ mô tả công việc. Hệ thống đối chiếu tên kỹ năng với từ điển chuẩn để PM xem và điều chỉnh trước khi lưu.
- **Cập nhật CV Sống.** Hồ sơ ghi lại công việc đã tham gia, chứng chỉ và biến động điểm kỹ năng từ công việc đã hoàn thành hoặc chứng chỉ được PM duyệt.
- **Đề xuất đội dự án.** Hệ thống lọc ứng viên theo kỹ năng và thời gian có thể nhận việc, rồi dùng quy hoạch tuyến tính nguyên hỗn hợp (MILP) để tìm đội theo ba chiến lược.
  - **Best Coverage Team** ưu tiên độ bao phủ kỹ năng.
  - **Cost Effective Team** giảm chi phí với điều kiện độ phù hợp đạt ít nhất 60%.
  - **Balanced Team** cân bằng độ phù hợp về kỹ năng và chi phí.
- **Gợi ý lộ trình học.** SkillGraph xác định khoảng cách giữa kỹ năng hiện có và yêu cầu công việc, từ đó gợi ý khóa học nội bộ, tài nguyên bên ngoài hoặc mentor phù hợp.

## Công nghệ sử dụng

Python và FastAPI cho API, Neo4j cho đồ thị tri thức, Gemini cho phân tích kỹ năng, PuLP và CBC cho tối ưu đội. Giao diện dùng HTML, CSS và JavaScript.

## Chạy thử trên máy

Cần Git, Python 3.11 trở lên và Docker Desktop. Mở Docker Desktop, đợi đến khi báo đang chạy, rồi dùng PowerShell.

### 1. Cài đặt và cấu hình

```powershell
git clone https://github.com/tienlelttt/AISC25_SkillGraph.git
cd AISC25_SkillGraph
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path -LiteralPath .env.local)) {
    Copy-Item -LiteralPath .env.example -Destination .env.local
}
```

Đặt mật khẩu riêng, tối thiểu 8 ký tự, cho `NEO4J_PASSWORD` trong `.env.local` trước khi khởi động Neo4j lần đầu. Điền thêm `GEMINI_API_KEY` nếu muốn bật gợi ý kỹ năng bằng AI. PM luôn có thể thêm kỹ năng thủ công. Tệp `.env.local` chứa mật khẩu và khóa thật nên chỉ giữ trên máy, không đưa lên GitHub.

### 2. Nạp dữ liệu mẫu, tạo tài khoản và chạy SkillGraph

```powershell
docker compose --env-file .env.local up -d --wait
.\.venv\Scripts\python.exe manage_db.py seed
.\.venv\Scripts\python.exe manage_db.py account --email admin@skillgraph.vn --name "Admin" --admin
.\.venv\Scripts\python.exe manage_db.py account --email pm@skillgraph.vn --name "Project Manager"
.\.venv\Scripts\python.exe manage_db.py projects --manager pm@skillgraph.vn
.\.venv\Scripts\python.exe main.py
```

Với dữ liệu thật, thay lệnh `seed` bằng [lệnh nhập nhân viên từ CSV](docs/van-hanh.md#quản-trị-neo4j-và-tài-khoản).

Nhập mật khẩu riêng cho từng tài khoản theo lời nhắc, tối thiểu 12 ký tự. Sau đó mở [SkillGraph](http://127.0.0.1:5000) và đăng nhập. Mỗi vai trò vào một trang riêng.

| Vai trò | Dùng để | Cách có tài khoản |
| --- | --- | --- |
| Admin | Quản lý nhân viên, tài khoản và PM phụ trách dự án | Lệnh `account --admin` ở trên |
| Project Manager | Quản lý dự án của mình, lập đội, duyệt chứng chỉ | Lệnh `account` ở trên hoặc Admin tạo trên web |
| Employee | Xem hồ sơ, lộ trình học và gửi chứng chỉ | Admin tạo trên web |

### 3. Mở lại những lần sau

Mở Docker Desktop, rồi chạy hai lệnh sau từ thư mục dự án. Dữ liệu và tài khoản cũ vẫn còn, không cần nạp lại.

```powershell
docker compose --env-file .env.local up -d --wait
.\.venv\Scripts\python.exe main.py
```

Nhấn `Ctrl+C` để dừng ứng dụng. Chạy `docker compose --env-file .env.local stop` nếu muốn dừng cả Neo4j. Khi gặp lỗi, xem [xử lý lỗi thường gặp](docs/van-hanh.md#xử-lý-lỗi-thường-gặp).

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Xem cách cấu hình Neo4j riêng cho [kiểm thử tích hợp](CONTRIBUTING.md#kiểm-thử-tích-hợp).

## Tài liệu dự án

- [Tài liệu nghiệp vụ](docs/brd/README.md) trình bày nghiệp vụ, use case, sơ đồ, kiến trúc, mô hình dữ liệu và các điểm còn mở.
- [Vận hành và bảo trì](docs/van-hanh.md) hướng dẫn quản trị tài khoản, cấu hình, theo dõi, sao lưu và phục hồi Neo4j.
- [Hướng dẫn đóng góp](CONTRIBUTING.md) quy định cách làm việc với `develop`, chia nhánh theo module và viết commit.

## Thành viên nhóm T.REX

Các thành viên thuộc Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin (ĐHQG TP.HCM).

| MSSV | Họ và tên | Email | Vai trò |
| --- | --- | --- | --- |
| 24521769 | Lê Thị Thanh Tiền | 24521769@gm.uit.edu.vn | Trưởng nhóm |
| 24521807 | Nguyễn Thị Thùy Trâm | 24521807@gm.uit.edu.vn | Thành viên |
| 24521776 | Nguyễn Trần Thủy Tiên | 24521776@gm.uit.edu.vn | Thành viên |
| 24521817 | Đoàn Thị Thùy Trang | 24521817@gm.uit.edu.vn | Thành viên |
| 24521808 | Bùi Phan Giáng Trân | 24521808@gm.uit.edu.vn | Thành viên |
