# 1. Tổng quan

[← Mục lục](README.md)

## 1.1 Bài toán

Công ty IT cần lập đội cho từng task. Quản lý dự án (PM) khó biết ai có đủ kỹ năng, ai còn thời gian và chi phí ra sao, vì hồ sơ năng lực chỉ được cập nhật định kỳ.

SkillGraph lưu nhân viên, kỹ năng, dự án và task trong một đồ thị, rồi dùng đồ thị đó để:

- gợi ý đội phù hợp theo kỹ năng, chi phí và công suất còn lại;
- cập nhật điểm kỹ năng của nhân viên từ task đã hoàn thành và chứng chỉ đã duyệt;
- chỉ ra kỹ năng còn thiếu, kèm khóa học và mentor.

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
| Tài khoản | Tra cứu, tạo, đặt lại mật khẩu, khóa, mở khóa | Không | Không |
| Hồ sơ nhân viên | Tra cứu, thêm, sửa, nhập CSV, ngừng và mở lại hoạt động | Tra cứu người đang hoạt động | Xem hồ sơ của mình |
| Dự án và task | Tra cứu mọi dự án, chuyển người phụ trách | Dự án của mình | Task của mình trong lịch sử |
| Kỹ năng của task, gợi ý AI | Không | Dự án của mình | Không |
| Giao và đổi thành viên | Không | Dự án của mình | Không |
| Chứng chỉ | Không | Duyệt yêu cầu của mọi nhân viên | Gửi của mình |
| Thông báo | Không | Không | Của mình |
| Lộ trình học, mentor, khóa học | Không | Không | Của mình |

Use case theo vai trò:

| Vai trò | Số use case | Use case |
| --- | --- | --- |
| Admin | 9 | UC01 đến UC04, UC06, UC13 đến UC16 |
| PM | 11 | UC01, UC04, UC05, UC07 đến UC13, UC20 |
| Employee | 7 | UC01, UC17 đến UC19, UC21 đến UC23 |
| Người vận hành | 1 | UC24 |

UC01 dùng chung cho ba vai trò, UC04 và UC13 dùng chung cho Admin và PM. Gemini API là tác nhân phụ của UC10.

Ví dụ: Lan và Minh đều là PM. Lan chỉ thấy dự án của Lan. Nếu Minh mở thẳng đường dẫn một dự án của Lan, hệ thống từ chối. Khi Minh lập đội, Minh biết An đã hết giờ nhưng không thấy An đang làm dự án nào của Lan.

## 1.4 Bảy nhóm chức năng

Hệ thống có 24 use case, chia thành 7 nhóm. Mỗi nhóm ứng với một module và một nhánh Git.

| Nhóm | Nhánh | Use case | Tính năng | Mã nguồn chính |
| --- | --- | --- | --- | --- |
| Tài khoản | `feature/auth` | UC01 đến UC03 | Đăng nhập, tra cứu, tạo, đặt lại mật khẩu, khóa | `skillgraph/api/auth.py`, `skillgraph/api/admin.py`, `skillgraph/application.py` |
| Dự án | `feature/project` | UC04 đến UC08 | Tra cứu, tạo, lưu trữ dự án, chuyển PM, quản lý và hoàn thành task | `skillgraph/api/projects.py`, `skillgraph/api/tasks.py`, `skillgraph/api/admin.py`, `skillgraph/services/task_service.py` |
| Kỹ năng và AI | `feature/ai` | UC09, UC10 | Chọn kỹ năng cho task, gợi ý bằng Gemini | `skillgraph/api/tasks.py`, `skillgraph/services/skill_analysis.py` |
| Phân công | `feature/assignment` | UC11, UC12 | Tìm đội, giao đội, đổi thành viên | `skillgraph/services/capacity.py`, `skillgraph/services/team_optimizer.py`, `skillgraph/services/task_service.py` |
| Nhân viên | `feature/employee` | UC13 đến UC20 | Tra cứu, hồ sơ, nhập CSV, ngừng hoạt động, thông báo, chứng chỉ | `skillgraph/api/admin.py`, `skillgraph/api/profiles.py`, `skillgraph/api/certificates.py`, `skillgraph/services/employee_profiles.py` |
| Lộ trình học | `feature/learning-path` | UC21 đến UC23 | Kỹ năng còn thiếu, mentor, khóa học | `skillgraph/services/employee_profiles.py`, `skillgraph/services/course_catalog.py` |
| Dữ liệu | `feature/data` | UC24 | Khởi tạo, sao lưu, phục hồi, kiểm tra dịch vụ | `skillgraph/tools/database_admin.py`, `compose.yaml`, `scripts` |

## 1.5 Kiến trúc

![Kiến trúc SkillGraph](../hinh/brd/01_kien_truc.png)

- `skillgraph/api` nhận yêu cầu HTTP, kiểm tra phiên và vai trò.
- `skillgraph/services` chứa quy tắc nghiệp vụ. Một số truy vấn đơn giản được viết ngay trong `skillgraph/api`.
- `skillgraph/tools` là lệnh quản trị, kết nối thẳng tới Neo4j. `skillgraph/api` dùng lại các hàm tạo tài khoản và ghi, nhập nhân viên ở đây.
- Các thay đổi liên quan với nhau được ghi trong cùng một giao dịch Neo4j.
- Giao diện là HTML trong `templates`, CSS và JavaScript trong `static`. Máy chủ phát cả giao diện lẫn API.

[← Mục lục](README.md) · [Quy tắc nghiệp vụ →](02_quy_tac_nghiep_vu.md)
