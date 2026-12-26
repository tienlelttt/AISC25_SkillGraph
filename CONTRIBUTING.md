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
- Tích hợp vào `develop` qua yêu cầu hợp nhất (PR). Ghi phạm vi, cách kiểm thử và kết quả trong PR. Nếu PR phụ thuộc PR khác, ghi rõ quan hệ phụ thuộc. Có thể tạm đặt nhánh của PR nền làm đích review rồi chuyển về `develop` sau khi phần nền đã hợp nhất.
- Giữ lịch sử trên nhánh đã chia sẻ. Nếu cần thay thế commit từng đẩy lên GitHub, thống nhất với người đang dùng nhánh và kiểm tra đầu nhánh từ xa trước khi đẩy.

```powershell
git switch develop
git pull --ff-only origin develop
git switch -c feat/ten-cong-viec
```

## Kiểm thử tích hợp

Nạp dữ liệu mẫu vào một Neo4j riêng cho kiểm thử. Đặt `SKILLGRAPH_TEST_NEO4J_URI` và `SKILLGRAPH_TEST_NEO4J_PASSWORD` trỏ đến cơ sở dữ liệu đó trước khi [chạy pytest](README.md#kiểm-thử). Các bài kiểm thử tích hợp tạo tài khoản và cập nhật dữ liệu mẫu. Pytest bỏ qua nhóm này khi thiếu cấu hình kết nối thử nghiệm.

## Trước khi đẩy lên GitHub

1. Chọn riêng các tệp thuộc đầu việc. Đọc lại `git diff --cached` và chạy `git diff --cached --check`.
2. Giữ khóa API, mật khẩu, cấu hình `.env.local`, bản sao Neo4j và dữ liệu kiểm thử riêng tư ở môi trường cục bộ. Dùng giá trị giả trong `.env.example`.
3. Chạy kiểm thử liên quan. Với thay đổi giao diện, kiểm tra trên điện thoại và máy tính.
