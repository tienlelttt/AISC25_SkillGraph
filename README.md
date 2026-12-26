<p align="center">
  <a href="https://www.uit.edu.vn/" title="Trường Đại học Công nghệ Thông tin">
    <img src="https://i.imgur.com/WmMnSRt.png" alt="Trường Đại học Công nghệ Thông tin | University of Information Technology">
  </a>
</p>

<h1 align="center"><b>AISC'25 - ADVANCED INFORMATION SYSTEMS CONTEST</b></h1>
<h2 align="center">SkillGraph – Nền tảng AI phân tích, kết nối kỹ năng và quản trị hồ sơ dự án nhân lực IT</h2>
<p align="center"><i>AI-powered Platform for IT Skill Analytics, Project Experience and Talent Matching</i></p>

## BẢNG MỤC LỤC
* [Giới thiệu cuộc thi AISC](#giới-thiệu-cuộc-thi-aisc)
* [Giới thiệu đồ án](#giới-thiệu-đồ-án)
* [Thành viên nhóm](#thành-viên-nhóm)
* [Công nghệ sử dụng](#công-nghệ-sử-dụng)
* [Cấu trúc dự án](#cấu-trúc-dự-án)
* [Hướng dẫn cài đặt và khởi chạy](#hướng-dẫn-cài-đặt-và-khởi-chạy)
* [Mô tả luồng nghiệp vụ & Kiến trúc](#mô-tả-luồng-nghiệp-vụ--kiến-trúc)
* [Kiểm thử ứng dụng](#kiểm-thử-ứng-dụng)
* [Làm việc với nhánh develop](#làm-việc-với-nhánh-develop)
* [Kỹ năng UI/UX](#kỹ-năng-uiux)
* [Tài liệu phân tích và thiết kế](docs/phan-tich-thiet-ke.md)
* [Ghi chú bảo trì](#ghi-chú-bảo-trì)

---

## GIỚI THIỆU CUỘC THI AISC
* **Tên cuộc thi:** Advanced Information Systems Contest 2025 (AISC’25)
* **Đơn vị tổ chức:** Khoa Hệ thống Thông tin, Trường Đại học Công nghệ Thông tin - ĐHQG TP.HCM
* **Định hướng:** Data Driven Business và Digital Business Ideas.

AISC là cuộc thi học thuật danh giá nhằm tạo cơ hội cho sinh viên ứng dụng kiến thức kỹ thuật hệ thống, khoa học dữ liệu, và AI để giải quyết các bài toán thực tiễn của doanh nghiệp hiện đại.

---

## GIỚI THIỆU ĐỒ ÁN
**SkillGraph** là nền tảng quản trị nguồn nhân lực IT toàn diện dựa trên **Đồ thị tri thức (Knowledge Graph)** và **Trí tuệ nhân tạo (AI)**. Hệ thống giúp doanh nghiệp loại bỏ các hồ sơ năng lực tĩnh lỗi thời để chuyển sang mô hình **CV Sống** cập nhật thời gian thực dựa trên tiến độ và kết quả công việc thực tế từ các dự án.

### Các Chức Năng Chính:
1. **Chuẩn hóa & Số hóa Kỹ năng (Skill Inventory Mapping):** Phân tích ngữ nghĩa để bóc tách kỹ năng từ mô tả công việc thông qua AI (Gemini API), tự động chuẩn hóa dựa trên bộ từ điển kỹ năng IT ngành chuẩn (`data/reference/skill_ontology.csv`).
2. **Quản lý Hồ sơ Sống (Live CV Profiles):** Điểm kỹ năng và chứng chỉ của nhân sự được tự động cập nhật liên tục dựa trên tasks hoàn thành và phê duyệt của quản lý (PM).
3. **Phân bổ Nguồn lực Chiến lược (Team Optimizer):** Sử dụng mô hình toán học MILP (Mixed Integer Linear Programming) với thư viện PuLP và CBC Solver để đề xuất đội ngũ tối ưu theo 3 chiến lược:
   - **Best Coverage Team:** Đội hình bao phủ kỹ năng tốt nhất.
   - **Cost Effective Team:** Đội hình tiết kiệm chi phí nhất (Match Score ≥ 60%).
   - **Balanced Team:** Cân bằng giữa chi phí và kỹ năng thông qua cơ chế chuẩn hóa toán học.
4. **Phân tích Khoảng cách & Lộ trình học tập (Learning Path Recommendation):** Tự động phát hiện khoảng cách kỹ năng (Skill Gap) dựa trên task thực tế và đề xuất các khóa học (nội bộ LMS/bên ngoài) cùng người hướng dẫn (Mentor) phù hợp.

---

## THÀNH VIÊN NHÓM (T.REX)

| STT | MSSV | Họ và tên | Khoa | Trường | Email | Vai trò |
|:---:|:---:|---|---|---|---|---|
| 1 | 24521769 | Lê Thị Thanh Tiền | Hệ thống thông tin | ĐH Công nghệ Thông tin ĐHQG HCM | 24521769@gm.uit.edu.vn | Trưởng nhóm |
| 2 | 24521807 | Nguyễn Thị Thùy Trâm | Hệ thống thông tin | ĐH Công nghệ Thông tin ĐHQG HCM | 24521807@gm.uit.edu.vn | Thành viên |
| 3 | 24521776 | Nguyễn Trần Thủy Tiên | Hệ thống thông tin | ĐH Công nghệ Thông tin ĐHQG HCM | 24521776@gm.uit.edu.vn | Thành viên |
| 4 | 24521817 | Đoàn Thị Thùy Trang | Hệ thống thông tin | ĐH Công nghệ Thông tin ĐHQG HCM | 24521817@gm.uit.edu.vn | Thành viên |
| 5 | 24521808 | Bùi Phan Giáng Trân | Hệ thống thông tin | ĐH Công nghệ Thông tin ĐHQG HCM | 24521808@gm.uit.edu.vn | Thành viên |

---

## CÔNG NGHỆ SỬ DỤNG

<p align="center">
  <img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Neo4j-008CC1?style=for-the-badge&logo=neo4j&logoColor=white" alt="Neo4j">
  <img src="https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/PuLP-FFD43B?style=for-the-badge&logo=python&logoColor=darkblue" alt="PuLP">
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5">
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white" alt="CSS3">
  <img src="https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript">
</p>

* **Backend:** FastAPI (Python) - Cung cấp API gateway, định tuyến nghiệp vụ và điều phối dữ liệu.
* **Database:** Neo4j (Graph Database) - Lưu trữ và phân tích đồ thị quan hệ thực thể (Nhân viên, Kỹ năng, Dự án, Task, Đề xuất).
* **AI Engine:** Google Gemini (`gemini-3.5-flash-lite`) - Tự động bóc tách kỹ năng từ văn bản mô tả dự án và task.
* **Optimization Engine:** PuLP & CBC Solver - Giải toán quy hoạch tuyến tính nguyên hỗn hợp (MILP) để đề xuất đội ngũ.
* **Frontend:** Vanilla HTML, CSS và JavaScript (mô hình Single Page App hướng module).

---

## CẤU TRÚC DỰ ÁN

```text
AISC25/
├── main.py                 # Khởi chạy FastAPI
├── manage_db.py            # Tạo schema, nạp CSV và quản lý tài khoản
├── team_optimizer.py       # Chạy đề xuất đội cho một dự án từ CLI
├── compose.yaml            # Neo4j Community và volume bền vững
├── requirements.txt
├── .env.example
├── skillgraph/
│   ├── application.py      # Khởi tạo FastAPI và kết nối các router
│   ├── config.py           # Cấu hình môi trường và Neo4j driver
│   ├── schemas.py          # Mô hình dữ liệu đầu vào
│   ├── api/                # Auth, hồ sơ, chứng nhận, dự án và task
│   ├── services/           # Hồ sơ, Gemini, vòng đời task và tối ưu đội
│   └── tools/              # Nghiệp vụ quản trị cơ sở dữ liệu
├── data/
│   ├── sample/             # Chín tệp CSV để dựng database mẫu
│   └── reference/          # Từ điển kỹ năng và danh mục khóa học
├── scripts/
│   └── backup_db.ps1       # Sao lưu Neo4j cục bộ
├── static/                 # JS và CSS cho Login, Employee và PM
├── templates/              # HTML cho Login, Employee và PM
├── tests/                  # Kiểm thử API và thuật toán
└── docs/                   # Phân tích, thiết kế và tiêu chí nghiệm thu
```

---

## HƯỚNG DẪN CÀI ĐẶT VÀ KHỞI CHẠY

### 1. Khởi chạy Neo4j Community và nạp dữ liệu

SkillGraph dùng Cypher để truy vấn kỹ năng tương đương, lịch sử công việc và đề xuất nhân sự. Neo4j Community chạy cục bộ miễn phí và giữ được mô hình đồ thị. PostgreSQL có thể lưu các quan hệ bằng bảng liên kết và cần viết lại tầng truy vấn.

Dùng Python 3.11 trở lên và Docker đang chạy. Nếu chưa có `.env.local`, tạo từ mẫu rồi đặt mật khẩu Neo4j riêng trước khi khởi động container lần đầu.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env.local
```

```powershell
docker compose --env-file .env.local up -d --wait
.\.venv\Scripts\python.exe manage_db.py seed
```

Mở [Neo4j Browser](http://localhost:17474/browser/), kết nối `bolt://127.0.0.1:17687` bằng tài khoản `neo4j` và mật khẩu trong `.env.local`. Importer nạp 9 CSV trong `data/sample`, gồm 80 nhân viên, 25 dự án, 171 task, 40 kỹ năng và 1.236 quan hệ. Có thể chạy lại để nạp dữ liệu mẫu còn thiếu. Dùng `manage_db.py init` nếu chỉ cần tạo schema.

### 2. Tạo tài khoản SkillGraph và chạy ứng dụng

```powershell
.\.venv\Scripts\python.exe manage_db.py account --email pm@skillgraph.vn --name "Project Manager"
.\.venv\Scripts\python.exe main.py
```

Lệnh tạo tài khoản yêu cầu mật khẩu từ 12 ký tự. Mở [SkillGraph](http://127.0.0.1:5000). Để tạo tài khoản Employee, thêm `--person-id` và dùng email trùng hồ sơ. Cấu hình `GEMINI_API_KEY` và tùy chọn `GEMINI_MODEL` để bật phân tích AI. Có thể thêm kỹ năng thủ công khi Gemini chưa cấu hình. Khóa có thể được tạo trong [Google AI Studio](https://aistudio.google.com/app/apikey).

### 3. Duy trì và phục hồi cơ sở dữ liệu

- **Duy trì dữ liệu**. Dữ liệu nằm trong volume `skillgraph-aisc25_data`. Compose đặt `restart: unless-stopped` để container tự khởi động lại khi Docker hoạt động trở lại, trừ khi container đã được dừng thủ công. Khi cần bật lại, mở Docker Desktop rồi dùng `docker compose --env-file .env.local up -d --wait`. Tránh `docker compose down -v` vì tùy chọn `-v` xóa volume. [Docker volumes](https://docs.docker.com/engine/storage/volumes/), [Docker restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/)
- **Theo dõi**. Dùng `docker compose --env-file .env.local ps` để kiểm tra container. Endpoint [health](http://127.0.0.1:5000/health) của ứng dụng thử chạy truy vấn và trả HTTP 503 nếu cơ sở dữ liệu không khả dụng. Truy cập cục bộ cần máy và Docker đang chạy.
- **Sao lưu**. Chạy `.\scripts\backup_db.ps1` sau các thay đổi dữ liệu quan trọng và trước khi nâng phiên bản. Script tạm dừng Neo4j, tạo `neo4j.dump` và mã SHA-256 trong thư mục `SkillGraphBackups` bên cạnh dự án, rồi khởi động lại. Giữ thêm một bản ở ổ đĩa khác hoặc kho riêng có kiểm soát truy cập. [Neo4j offline dump](https://neo4j.com/docs/operations-manual/current/backup-restore/offline-backup/)
- **Phục hồi**. Kiểm tra SHA-256 rồi nạp dump vào volume mới bằng `neo4j-admin database load neo4j --from-path=/backups`. Khởi động thử bản phục hồi và đối chiếu dữ liệu trước khi chuyển ứng dụng sang volume mới. Dump chứa database `neo4j`. Tài khoản quản trị Neo4j và mật khẩu Bolt của container mới được cấu hình riêng. [Neo4j Docker dump and load](https://neo4j.com/docs/operations-manual/current/docker/dump-load/)
- **AuraDB Free**. Khi cần demo qua Internet, AuraDB Free tiếp tục hỗ trợ Cypher. Theo Neo4j, instance Free bị tạm dừng sau 72 giờ không có thay đổi dữ liệu và có thể bị xóa tự động sau 30 ngày ở trạng thái tạm dừng. Khi instance còn Paused, thử Resume và tải snapshot. Khi instance đã bị xóa, cần dump đã lưu hoặc dữ liệu gốc để dựng lại. [Chính sách AuraDB Free](https://support.neo4j.com/s/article/17480821630355--Aura-Instance-Access-Issues-Understanding-Pausing-Resuming-and-Auto-Delete-Policy)

---

## MÔ TẢ LUỒNG NGHIỆP VỤ & KIẾN TRÚC

### 1. Luồng Tổng quan Kiến trúc Hệ thống
Hệ thống SkillGraph hoạt động dựa trên mô hình phân tầng chặt chẽ:
* **Tầng Giao Diện (Presentation Layer):** Gửi các yêu cầu fetch bất đồng bộ (Asynchronous) đến API Server.
* **Tầng Xử Lý (FastAPI Application Layer):** Nhận request, xử lý nghiệp vụ, gọi AI Gemini để bóc tách từ khóa, đối sánh chuẩn hóa với từ điển `data/reference/skill_ontology.csv` trên bộ nhớ đệm hoặc DB, và trả về dữ liệu JSON.
* **Tầng Dữ Liệu (Neo4j Graph Stores):** Lưu trữ toàn bộ thực thể dưới dạng các nút và quan hệ ngữ nghĩa: `(Person)-[:HAS_SKILL]->(Skill)`, `(Task)-[:REQUIRES]->(Skill)`.

### 2. Luồng Đề xuất Team (Team Optimizer Flow)
Khi PM bấm nút **Find Team** trên giao diện:
1. Backend lọc nhanh các ứng viên khả dụng (có trạng thái `available > 0`) và sở hữu kỹ năng liên quan hoặc tương đương thông qua đồ thị Neo4j (Two-phase Filtering).
2. Module `team_optimizer.py` tiếp nhận tập ứng viên đã thu gọn và giải bài toán tối ưu tổ hợp tuyến tính (MILP) bằng CBC Solver.
3. Trả về kết quả hiển thị cho PM theo 3 phương án lựa chọn và lưu các node `:Recommendation` tương ứng vào Neo4j.

### 3. Luồng Phân tích Kỹ năng qua AI
Khi PM viết mô tả task mới:
1. Mô tả được gửi đến Gemini API kèm danh sách tên kỹ năng từ `data/reference/skill_ontology.csv`.
2. AI tự động trích xuất các kỹ năng phù hợp nhất mà chỉ dùng các tên chính xác trong từ điển (Ontology Mapping), trả về định dạng JSON chuẩn.
3. PM xem, chỉnh sửa trọng số kỹ năng và nhấn lưu để đồng bộ liên kết `:REQUIRES` vào cơ sở dữ liệu Neo4j.

---

## KIỂM THỬ ỨNG DỤNG
Chúng tôi đã tích hợp bộ kiểm thử tự động với `pytest` và `httpx` để kiểm tra các luồng nghiệp vụ API quan trọng.

Để chạy kiểm thử:
```bash
python -m pytest -q
```

---

Đặt SKILLGRAPH_TEST_NEO4J_URI và SKILLGRAPH_TEST_NEO4J_PASSWORD để chạy test tích hợp trên Neo4j thử nghiệm đã nạp CSV. Dùng bản sao riêng vì các test tạo tài khoản và cập nhật dữ liệu mẫu.

## LÀM VIỆC VỚI NHÁNH DEVELOP

Xem [quy tắc đóng góp và viết commit](CONTRIBUTING.md).

`develop` là nhánh tích hợp. Bắt đầu từ bản mới nhất và đặt tên nhánh theo mục đích. Dùng `feat/` cho tính năng, `fix/` cho sửa lỗi, `chore/` cho công cụ hoặc cấu hình.

```powershell
git switch develop
git pull --ff-only origin develop
git switch -c feat/ten-cong-viec
```

1. **Chuẩn bị**. Tách thay đổi công cụ hoặc phụ thuộc khỏi thay đổi nghiệp vụ để có thể review riêng.
2. **Triển khai**. Giữ commit theo một mục đích. Đưa PR về `develop`. Nếu PR giao diện dựa trên PR công cụ, đặt nhánh công cụ làm đích review tạm thời và đổi về `develop` sau khi PR công cụ đã merge.
3. **Kiểm thử và review**. Ghi kết quả kiểm thử trong PR. Dùng Neo4j riêng cho các test có ghi dữ liệu. Kiểm tra danh sách tệp staged và `git diff --cached --check` trước khi push.
4. **Giữ bí mật cục bộ**. Dùng `.env.example` cho mẫu. Để khóa API, mật khẩu, `.env.local`, bản dump và tệp kiểm thử riêng ngoài commit.

## KỸ NĂNG UI/UX

[UI/UX Pro Max](.agents/skills/ui-ux-pro-max/SKILL.md) nằm trong thư mục kỹ năng của repo. Thông tin [nguồn và phiên bản](.agents/skills/ui-ux-pro-max/UPSTREAM.md) đi kèm bản cài.

```powershell
python .\.agents\skills\ui-ux-pro-max\scripts\search.py "internal workforce dashboard accessible light" --design-system --density 7 -p SkillGraph
```

## GHI CHÚ BẢO TRÌ

1. **Khử cứng thông tin (Portability):**
   Toàn bộ JavaScript frontend đã được cập nhật từ đường dẫn tuyệt đối (chứa `http://127.0.0.1:5000`) sang đường dẫn tương đối (ví dụ: `/api/v1`). Điều này cho phép deploy ứng dụng chạy mượt mà trên bất cứ cổng (port) hoặc tên miền (domain) nào mà không lo lỗi CORS hay Connection Refused.
2. **Quản lý Kết nối Database:**
   Các API dùng chung Neo4j driver theo vòng đời ứng dụng. Biến môi trường của tiến trình được ưu tiên, sau đó đến .env.local và .env. Khi chạy qua HTTPS, đặt SESSION_COOKIE_SECURE=true.
3. **Bản thể kỹ năng (Skill Ontology):**
   Khi có công nghệ hoặc kỹ năng mới phát sinh trong doanh nghiệp, hãy cập nhật tệp `data/reference/skill_ontology.csv` để AI Gemini nhận diện và map chính xác.
