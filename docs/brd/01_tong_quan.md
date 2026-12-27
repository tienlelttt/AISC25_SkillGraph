# 1. Tổng quan

[← Mục lục](README.md)

## 1.1 Bài toán

Công ty IT cần lập đội cho từng task. Quản lý dự án (PM) khó biết ai có đủ kỹ năng, ai còn thời gian và chi phí ra sao, vì hồ sơ năng lực chỉ được cập nhật định kỳ.

SkillGraph lưu nhân viên, kỹ năng, dự án và task trong một đồ thị, rồi dùng đồ thị đó để:

- gợi ý đội phù hợp theo kỹ năng, chi phí và công suất còn lại;
- cập nhật điểm kỹ năng của nhân viên từ task đã hoàn thành và chứng chỉ đã duyệt;
- chỉ ra kỹ năng còn thiếu, kèm khóa học và người hướng dẫn.

## 1.2 Phạm vi

| Trong phạm vi | Ngoài phạm vi |
| --- | --- |
| Tài khoản, phân quyền theo vai trò | Chấm công, tính lương, nghỉ phép |
| Dự án, task, yêu cầu kỹ năng | Theo dõi tiến độ chi tiết trong từng task |
| Gợi ý, giao và đổi thành viên đội | Đồng bộ với hệ thống nội bộ công ty (Jira, ERP), để lại làm hướng mở rộng |
| Hồ sơ năng lực, chứng chỉ, lộ trình học | Tổ chức khóa học, chấm bài |

## 1.3 Tác nhân

| Tác nhân | Việc chính | Trạng thái |
| --- | --- | --- |
| Project Manager (PM) | Tạo và quản lý dự án của mình, lập đội, hoàn thành task, duyệt chứng chỉ | Có |
| Employee | Xem hồ sơ, lộ trình học của mình, gửi chứng chỉ | Có |
| Admin | Quản lý nhân viên, tài khoản và người phụ trách dự án trên web | Có |
| Người vận hành | Chạy lệnh nạp dữ liệu, tạo tài khoản, sao lưu trên máy chủ | Có |
| Gemini API | Gợi ý kỹ năng từ mô tả task | Có |

Quyền theo vai trò:

| Chức năng | Admin | PM | Employee |
| --- | --- | --- | --- |
| Tài khoản | Tạo, đặt lại mật khẩu, khóa | Không | Không |
| Hồ sơ nhân viên | Thêm, sửa, nhập CSV, ngừng hoạt động | Xem | Xem hồ sơ của mình |
| Dự án và task | Xem PM, nhân viên của mọi dự án và chuyển người phụ trách | Dự án của mình | Task của mình trong lịch sử |
| Giao và đổi thành viên | Không | Dự án của mình | Không |
| Chứng chỉ | Không | Duyệt yêu cầu của mọi nhân viên | Gửi của mình |
| Lộ trình học | Không | Không | Của mình |

Ví dụ: Lan và Minh đều là PM. Lan chỉ thấy dự án của Lan. Nếu Minh mở thẳng đường dẫn một dự án của Lan, hệ thống từ chối. Khi Minh lập đội, Minh biết An đã hết giờ nhưng không thấy An đang làm dự án nào của Lan.

## 1.4 Bảy module

| Module | Nhánh | Use case | Mã nguồn chính |
| --- | --- | --- | --- |
| Tài khoản | `feature/auth` | UC01, UC02 | `skillgraph/api/auth.py`, `skillgraph/api/admin.py`, `skillgraph/application.py` |
| Dự án | `feature/project` | UC03 đến UC06 | `skillgraph/api/projects.py`, `skillgraph/api/tasks.py`, `skillgraph/services/task_service.py` |
| Phân công | `feature/assignment` | UC08, UC09 | `skillgraph/services/capacity.py`, `skillgraph/services/team_optimizer.py` |
| AI | `feature/ai` | UC07 | `skillgraph/services/skill_analysis.py` |
| Nhân viên | `feature/employee` | UC10 đến UC14 | `skillgraph/api/admin.py`, `skillgraph/api/profiles.py`, `skillgraph/api/certificates.py`, `skillgraph/services/employee_profiles.py` |
| Lộ trình học | `feature/learning-path` | UC15 | `skillgraph/services/course_catalog.py`, `skillgraph/services/employee_profiles.py` |
| Dữ liệu | `feature/data` | UC16 | `skillgraph/tools/database_admin.py`, `compose.yaml`, `scripts` |

## 1.5 Kiến trúc

![Kiến trúc SkillGraph](../hinh/brd/01_kien_truc.png)

- `skillgraph/api` nhận yêu cầu HTTP, kiểm tra phiên và vai trò.
- `skillgraph/services` chứa quy tắc nghiệp vụ. Một số truy vấn đơn giản được viết ngay trong `skillgraph/api`.
- `skillgraph/tools` là lệnh quản trị, kết nối thẳng tới Neo4j.
- Các thay đổi liên quan với nhau được ghi trong cùng một giao dịch Neo4j.
- Giao diện là HTML trong `templates`, CSS và JavaScript trong `static`. Máy chủ phát cả giao diện lẫn API.

[← Mục lục](README.md) · [Quy tắc nghiệp vụ →](02_quy_tac_nghiep_vu.md)
