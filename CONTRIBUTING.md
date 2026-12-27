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

Mỗi module có một nhánh dùng lâu dài. Sửa phần nào thì làm trên nhánh của module đó.

| Nhánh | Phạm vi |
| --- | --- |
| `feature/auth` | Đăng nhập, phiên và phân quyền |
| `feature/project` | Dự án, task, hoàn thành và lưu trữ |
| `feature/assignment` | Công suất, tìm đội và gán đội |
| `feature/ai` | Gemini và từ điển kỹ năng |
| `feature/employee` | Hồ sơ, điểm kỹ năng, chứng chỉ và thông báo |
| `feature/learning-path` | Khoảng cách kỹ năng, khóa học và mentor |
| `feature/data` | Neo4j, dữ liệu mẫu, sao lưu và vận hành |

- Đặt tên nhánh bằng tiếng Anh. Với tài liệu, công cụ hoặc thay đổi chung cho nhiều module, tạo nhánh `chore/` từ `develop`.
- Cập nhật nhánh module từ `develop` trước khi bắt đầu sửa.
- Nếu một việc chạm nhiều module, tách commit theo module khi có thể. Phần không tách được đặt ở module chịu thay đổi chính.
- Giữ lịch sử trên nhánh đã chia sẻ. GitHub chặn force push vào `develop`.

```powershell
git switch develop
git pull --ff-only origin develop
git switch feature/project
git merge develop
```

## Thêm hoặc sửa tính năng

| Việc cần làm | Nơi đặt mã |
| --- | --- |
| Đường dẫn API và phân quyền | `skillgraph/api/`, mỗi module một tệp |
| Quy tắc nghiệp vụ, truy vấn dùng lại | `skillgraph/services/` |
| Kiểm tra dữ liệu gửi lên | `skillgraph/schemas.py` |
| Màn hình riêng của từng vai trò | `static/admin/`, `static/pm/`, `static/employee/` |
| Phần dùng chung của mọi màn hình | `static/common/` |

Các phần dùng chung trong `static/common/`:

- `client.js`: gọi API bằng `apiFetch`. Hàm này xử lý mất mạng, hết giờ chờ, hết phiên và lỗi máy chủ, nên không gọi `fetch` trực tiếp.
- `ui.js`: `showLoading`, `showEmpty`, `showError` cho danh sách; `bindForm` cho biểu mẫu trong hộp thoại; `runAction` cho nút bấm; `toast` và `confirmAction` thay cho `alert` và `confirm`.
- `theme.css` giữ màu, `ui.css` giữ nút, icon, biểu mẫu, bảng và hộp thoại. Tệp CSS của từng màn hình chỉ chứa phần bố cục riêng.
- Mỗi vùng có một nút `btn-primary`, các nút khác dùng `btn-secondary`, nút trong dòng bảng dùng `icon-btn` kèm `title` và `aria-label`. Trạng thái dùng `status-tag` với lớp `active`, `in-progress`, `planning` hoặc `inactive`; icon và màu do `ui.css` lo.
- `icons/`: bộ Phosphor Duotone. Tra tên icon tại [phosphoricons.com](https://phosphoricons.com).

Trước khi coi một tính năng là xong:

1. Mỗi màn hình có đủ trạng thái đang tải, trống, lỗi và thành công. Ô nhập có nhãn và chữ mẫu.
2. Lỗi do người khác vừa sửa dữ liệu trả mã 409, không tìm thấy trả 404, để giao diện biết cần tải lại danh sách.
3. API mới có kiểm thử cho trường hợp đúng, sai quyền và dữ liệu sai.
4. Thay đổi nghiệp vụ hoặc đường dẫn API được cập nhật trong `docs/brd/`.

Mỗi lần máy chủ khởi động với mã mới, trang đang mở sẽ báo người dùng tải lại. Không cần tự đổi số phiên bản.

## Trước khi đẩy lên GitHub

1. Chọn riêng các tệp thuộc đầu việc. Đọc lại `git diff --cached` và chạy `git diff --cached --check`.
2. Tuyệt đối không commit khóa API, mật khẩu, `.env`, `.env.local`, bản sao Neo4j hoặc dữ liệu cá nhân. Mã nguồn đọc các giá trị này từ biến môi trường. Để trống chúng trong `.env.example`.
3. Chạy lệnh sau để tìm khóa và mật khẩu trong phần sắp commit. Xem lại từng dòng được in ra. Mật khẩu giả trong `tests` là hợp lệ.

```powershell
git diff --cached | Select-String -Pattern '^\+.*(AIza|AQ\.|databases\.neo4j\.io|PRIVATE KEY|(password|secret|token|api_?key)[''"]?\s*[:=]\s*[''"]?[^\s''"]{8,})'
```

Nếu một khóa đã lên GitHub, đổi hoặc hủy khóa đó ngay rồi mới xử lý lịch sử Git. Repo đang công khai nên xem như người khác đã đọc được.

## Chạy kiểm thử trên máy

Chạy kiểm thử trên máy trước khi merge vào `develop` và chạy lại khi mã thay đổi.

Cài thư viện theo [README](README.md), rồi chạy lệnh sau từ thư mục dự án trên PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -q -rs
```

Trên macOS hoặc Linux, dùng `.venv/bin/python -m pytest -q -rs`. Với thay đổi giao diện, kiểm tra thêm các màn hình liên quan trên điện thoại và máy tính.

### Kiểm thử tích hợp

Với thay đổi liên quan đến Neo4j, chạy cả nhóm kiểm thử tích hợp trên một cơ sở dữ liệu thử nghiệm có dữ liệu mẫu. Pytest bỏ qua nhóm này nếu thiếu `SKILLGRAPH_TEST_NEO4J_URI` hoặc `SKILLGRAPH_TEST_NEO4J_PASSWORD`. Dùng `-rs` để xem lý do những bài bị bỏ qua.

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

## Hợp nhất vào develop

Không bắt buộc mở PR. Sau khi kiểm thử đạt trên nhánh module, đẩy nhánh rồi merge vào `develop`. Nếu merge có xung đột hoặc `develop` có thay đổi mới, chạy lại kiểm thử trước khi đẩy `develop`.

```powershell
git push origin feature/project
git switch develop
git pull --ff-only origin develop
git merge --no-ff feature/project
.\.venv\Scripts\python.exe -m pytest -q -rs
git push origin develop
```

Khi cần người khác xem xét, có thể mở PR từ nhánh module vào `develop` và ghi kết quả kiểm thử trong PR.
