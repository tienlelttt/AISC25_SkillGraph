# Đóng góp cho SkillGraph

## Viết commit

Dùng mẫu `type(phạm-vi): nội dung`. Viết phạm vi, tiêu đề và mô tả bằng tiếng Việt có dấu. Mã loại giữ theo Conventional Commits. Đặt tiêu đề ngắn, bắt đầu bằng động từ và nêu thay đổi cụ thể.

| Loại | Khi dùng | Ví dụ |
| --- | --- | --- |
| `feat` | Thêm tính năng | `feat(nhân-viên): thêm chức năng gửi chứng chỉ` |
| `fix` | Sửa lỗi | `fix(phân-công): chặn giao việc vượt công suất` |
| `refactor` | Tổ chức lại mã, giữ hành vi | `refactor(dữ-liệu): dùng chung phiên kết nối Neo4j` |
| `docs` | Cập nhật tài liệu | `docs(thiết-kế): mô tả cách lưu trữ công việc` |
| `test` | Thêm hoặc sửa kiểm thử | `test(phân-công): kiểm tra hai yêu cầu giao việc đồng thời` |
| `chore` | Cập nhật công cụ, cấu hình hoặc phụ thuộc | `chore(giao-diện): ghim phiên bản UI/UX Pro Max` |
| `ci` | Cập nhật quy trình tự động | `ci(kiểm-thử): chạy bộ kiểm thử khi mở yêu cầu hợp nhất` |

Mỗi commit phục vụ một mục đích. Có thể gộp mã sửa lỗi và bài kiểm thử hồi quy của chính lỗi đó. Với thay đổi cần thêm ngữ cảnh, dùng phần mô tả để ghi lý do và ảnh hưởng.

## Làm việc trên nhánh

- Mỗi đầu việc dùng một nhánh. Tạo nhánh mới từ `develop` mới nhất khi bắt đầu đầu việc mới. Nếu đầu việc đã có nhánh, tiếp tục trên nhánh đó và chia các giai đoạn bằng commit.
- Dùng `feat/`, `fix/` hoặc `chore/` ở đầu tên nhánh theo loại công việc. Đồng bộ với nhánh đích trước khi tích hợp để phát hiện xung đột sớm.
- Tách thay đổi công cụ hoặc phụ thuộc khỏi thay đổi nghiệp vụ khi cần review riêng.
- Nếu PR phụ thuộc PR khác, ghi rõ quan hệ phụ thuộc. Có thể tạm đặt nhánh của PR nền làm đích review rồi chuyển về `develop` sau khi phần nền đã hợp nhất.
- Giữ lịch sử trên nhánh đã chia sẻ. Nếu cần thay thế commit từng đẩy lên GitHub, thống nhất với người đang dùng nhánh và kiểm tra đầu nhánh từ xa trước khi đẩy.

```powershell
git switch develop
git pull --ff-only origin develop
git switch -c feat/ten-cong-viec
```

## Trước khi đẩy lên GitHub

1. Chọn riêng các tệp thuộc đầu việc. Đọc lại `git diff --cached` và chạy `git diff --cached --check`.
2. Giữ khóa API, mật khẩu, cấu hình `.env.local`, bản sao Neo4j và dữ liệu kiểm thử riêng tư ở môi trường cục bộ. Dùng giá trị giả trong `.env.example`.

## Chạy kiểm thử trên máy

Người mở PR tự chạy kiểm thử trước khi gửi duyệt và chạy lại sau khi có thay đổi mã. Team dùng kết quả kiểm thử thủ công trong PR.

Cài thư viện theo [README](README.md), rồi chạy lệnh sau từ thư mục dự án trên PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Trên macOS hoặc Linux, dùng `.venv/bin/python -m pytest -q -rs`. Với thay đổi giao diện, kiểm tra thêm các màn hình liên quan trên điện thoại và máy tính.

### Kiểm thử tích hợp

Với thay đổi liên quan đến Neo4j, chạy cả nhóm kiểm thử tích hợp trên một cơ sở dữ liệu thử nghiệm có dữ liệu mẫu. Pytest bỏ qua nhóm này nếu thiếu `SKILLGRAPH_TEST_NEO4J_URI` hoặc `SKILLGRAPH_TEST_NEO4J_PASSWORD`. Dùng `-rs` để xem lý do và ghi rõ những bài bị bỏ qua trong PR.

Có thể khởi động Neo4j riêng bằng Docker Compose. Mở một cửa sổ PowerShell dành cho kiểm thử, nhập mật khẩu riêng của cơ sở dữ liệu thử nghiệm và chạy từ thư mục dự án.

```powershell
$skillgraphTestPassword = Read-Host 'Mật khẩu Neo4j thử nghiệm' -AsSecureString
$env:NEO4J_PASSWORD = [pscredential]::new('neo4j', $skillgraphTestPassword).GetNetworkCredential().Password
$env:NEO4J_USER = 'neo4j'
$env:NEO4J_DATABASE = 'neo4j'
$env:SKILLGRAPH_HTTP_PORT = '27474'
$env:SKILLGRAPH_BOLT_PORT = '27687'
$env:NEO4J_URI = "bolt://127.0.0.1:$env:SKILLGRAPH_BOLT_PORT"
$env:SKILLGRAPH_TEST_NEO4J_URI = $env:NEO4J_URI
$env:SKILLGRAPH_TEST_NEO4J_PASSWORD = $env:NEO4J_PASSWORD

docker compose --env-file .env.example -p skillgraph-test up -d --wait
if ($LASTEXITCODE -ne 0) { throw 'Neo4j thử nghiệm chưa sẵn sàng.' }
.\.venv\Scripts\python.exe manage_db.py seed
if ($LASTEXITCODE -ne 0) { throw 'Nạp dữ liệu mẫu thất bại.' }
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Dự án Compose `skillgraph-test` có cổng và volume riêng vì các bài kiểm thử tạo tài khoản và cập nhật dữ liệu mẫu. Sau khi kiểm thử, chạy `docker compose --env-file .env.example -p skillgraph-test down` rồi đóng cửa sổ PowerShell dành cho kiểm thử.

## Mở PR và duyệt trước khi merge

1. Push nhánh của đầu việc. Trên GitHub, mở PR với nhánh đích (`base`) là `develop`.
2. Ghi phạm vi thay đổi, lệnh và kết quả kiểm thử, gồm số bài đạt, lỗi và bài bỏ qua nếu có. Bổ sung bước kiểm tra giao diện nếu PR thay đổi giao diện.
3. Mời một thành viên khác có quyền ghi trên repo xem mã và chọn **Approve** trên PR. Sau khi xử lý các góp ý và kiểm thử lại phần vừa sửa, chỉ merge khi GitHub ghi nhận ít nhất **1 lượt duyệt hợp lệ**.
