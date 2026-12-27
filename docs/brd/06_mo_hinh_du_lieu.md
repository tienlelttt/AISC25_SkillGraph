# 6. Mô hình dữ liệu

[← Mục lục](README.md)

SkillGraph lưu toàn bộ dữ liệu trong Neo4j Community 5.26. Khóa học và từ điển kỹ năng nằm trong tệp ở [data/reference](../../data/reference).

![Mô hình đồ thị](../hinh/brd/05_mo_hinh_do_thi.png)

## 6.1 Nút

| Nút | Khóa duy nhất | Thuộc tính khác |
| --- | --- | --- |
| `Account` | `email` | `role`, `displayName`, `passwordHash`, `lockedAt`, `lockedBy` |
| `AuthSession` | `tokenHash` | `expiresAt` |
| `Person` | `personId` | `personName`, `gmail`, `position`, `department`, `competencyLevels`, `experienceYears`, `costPerHour`, `capacity`, `available`, `certification`, `deactivatedAt` |
| `Skill` | `skill_name` | `skill_type`, `detail_category` |
| `Project` | `projectId` | `projectName`, `clientName`, `description`, `domain`, `budget`, `pStartDate`, `pEndDate`, `archivedAt` |
| `Task` | `taskId` | `taskName`, `status`, `teamSize`, `workloadHours`, `difficulty`, `tStartDate`, `tEndDate`, `revision`, `archivedAt` |
| `Recommendation` | Không có | `strategy`, `match_score`, `total_cost_per_hour`, `total_cost_estimate`, `status` |
| `Request` | `requestId` | `certName`, `fileName`, `evidence`, `submittedDate`, `status`, `targetSkill`, `points`, `requestedPoints`, `decidedAt`, `decidedBy` |
| `Notification` | Không có | `message`, `date`, `readAt` |

Ghi chú:

- `capacity` là số giờ mỗi tuần. `available` là tỷ lệ phần trăm công suất được phép dùng. Màn hình hồ sơ hiển thị phần còn lại trong ngày, không phải giá trị `available` đã lưu.
- `lockedAt` có giá trị khi tài khoản bị khóa, `deactivatedAt` khi nhân viên ngừng hoạt động, `readAt` khi thông báo đã đọc.
- `certification` là chuỗi tên chứng chỉ, cách nhau bằng dấu phẩy.
- `revision` đổi mỗi khi yêu cầu của task thay đổi, để không lưu nhầm đề xuất đã cũ.
- `Project` cũng có `status` khi tạo, nhưng trạng thái hiển thị được suy ra từ task theo BR-11.
- `Skill` trong dữ liệu cũ có thể dùng `skillName`. Phần lớn truy vấn đọc được cả hai, riêng lộ trình học chỉ đọc `skill_name`.
- Khi lập đội, `IS_EQUIVALENT_TO` chỉ tính theo chiều mũi tên. Lộ trình học xét cả hai chiều.

## 6.2 Quan hệ

| Quan hệ | Thuộc tính | Ý nghĩa |
| --- | --- | --- |
| `(Account)-[:HAS_SESSION]->(AuthSession)` | | Phiên đang mở |
| `(Account)-[:FOR_EMPLOYEE]->(Person)` | | Tài khoản Employee của nhân viên |
| `(Account)-[:MANAGES]->(Project)` | `assignedAt`, `assignedBy` | PM phụ trách, mỗi dự án có nhiều nhất một người |
| `(Person)-[:HAS_SKILL]->(Skill)` | `levelSkill`, `trend`, `lastUpdated`, `lastUsedDate` | Điểm kỹ năng và mức tăng gần nhất |
| `(Skill)-[:IS_EQUIVALENT_TO]->(Skill)` | `equivalenceScore` | Kỹ năng thay thế được, hệ số từ 0 đến 1 |
| `(Project)-[:CONTAIN_TASK]->(Task)` | | Task thuộc dự án |
| `(Task)-[:REQUIRES]->(Skill)` | `requiredLevel`, `priority` | Yêu cầu kỹ năng |
| `(Person)-[:WORK_ON]->(Task)` | `skillMatch`, `feedback`, `completionDate`, `joinedDate` | Thành viên đội. `joinedDate` chỉ có ở người vào thay |
| `(Person)-[:WORKED_ON]->(Task)` | `feedback`, `completionDate` | Thành viên đội trong dữ liệu mẫu. Mã đọc như `WORK_ON` |
| `(Person)-[:LEFT_TASK]->(Task)` | `skillMatch`, `feedback`, `leftDate`, `replacedBy` | Người đã rời đội. `replacedBy` là email PM đã đổi |
| `(Task)-[:HAS_RECOMMENDATION]->(Recommendation)` | | Đội được đề xuất |
| `(Recommendation)-[:INCLUDES_PERSON]->(Person)` | | Người trong đội đề xuất |
| `(Person)-[:SUBMITTED]->(Request)` | | Chứng chỉ đã gửi |
| `(Person)-[:HAS_NOTIF]->(Notification)` | | Thông báo của nhân viên |

## 6.3 Ràng buộc

Lệnh `manage_db.py init` tạo 7 ràng buộc duy nhất ứng với cột khóa ở mục 6.1. Các quy tắc còn lại, như email nhân viên không trùng, mức kỹ năng từ 1 đến 5 hay trạng thái hợp lệ, do ứng dụng kiểm tra. Neo4j Community không hỗ trợ ràng buộc bắt buộc có thuộc tính.

[← Yêu cầu phi chức năng](05_yeu_cau_phi_chuc_nang.md) · [Mục lục](README.md) · [Điểm còn mở →](07_diem_con_mo.md)
