
# Phân tích và thiết kế SkillGraph

SkillGraph lập đội dự án theo kỹ năng, chi phí và khả năng nhận việc. Hồ sơ nhân viên ghi nhận task đã tham gia và điểm kỹ năng từ công việc hoặc chứng chỉ đã duyệt. Dữ liệu mẫu gồm 9 tệp CSV và chạy trên Neo4j Community.

## Tác nhân và phạm vi

| Tác nhân | Thao tác được cấp quyền |
| --- | --- |
| Khách | Mở trang đăng nhập và kiểm tra trạng thái dịch vụ. |
| Employee | Xem hồ sơ, kỹ năng, lịch sử, lộ trình học và thông báo của chính mình. Gửi chứng chỉ kèm PDF. |
| Project Manager | Quản lý dự án và task, gợi ý kỹ năng và đội, phân công, hoàn thành task, xem nhân sự và xử lý chứng chỉ. |
| Quản trị cục bộ | Tạo tài khoản, nhập nhân viên từ CSV, nạp dữ liệu mẫu, kiểm tra dịch vụ, sao lưu và phục hồi Neo4j. |

PM có phạm vi quản lý toàn bộ dữ liệu trong một instance. Mật khẩu được băm bằng Argon2. Phiên đăng nhập có hạn 8 giờ, dùng cookie HttpOnly và có thể thu hồi khi đăng xuất hoặc đổi mật khẩu. FastAPI kiểm tra quyền ở API và đối chiếu mã hồ sơ khi Employee truy cập dữ liệu cá nhân.

## Kiến trúc

```mermaid
flowchart LR
    PM[Project Manager] --> UI[Dashboard PM và Employee]
    Employee --> UI
    UI --> API[FastAPI và xác thực phiên]
    API --> Services[Quy tắc nghiệp vụ]
    Services --> DB[(Neo4j Community)]
    Services --> CBC[PuLP và CBC]
    Services --> Gemini[Gemini API]
    Services --> Courses[Danh mục khóa học]
```

Thư mục `skillgraph/api` xử lý yêu cầu HTTP và phân quyền. `skillgraph/services` thực hiện các quy tắc nghiệp vụ. `skillgraph/tools` chứa công cụ quản trị. Giao diện dùng HTML trong `templates` và CSS, JavaScript trong `static`. FastAPI quản lý vòng đời của Neo4j driver. Các thay đổi liên quan được ghi trong cùng giao dịch.

## Mô hình dữ liệu đồ thị

```mermaid
flowchart LR
    A[Account] -->|FOR_EMPLOYEE| P[Person]
    A -->|HAS_SESSION| AS[AuthSession]
    P -->|"HAS_SKILL: điểm, biến động"| S[Skill]
    S -->|IS_EQUIVALENT_TO| S2[Skill tương đương]
    PJ[Project] -->|CONTAIN_TASK| T[Task]
    P -->|"WORK_ON hoặc WORKED_ON: điểm ghép, phản hồi"| T
    T -->|"REQUIRES: mức tối thiểu, độ ưu tiên"| S
    T -->|HAS_RECOMMENDATION| TR[Recommendation]
    TR -->|INCLUDES_PERSON| P
    P -->|SUBMITTED| R[Request]
    P -->|HAS_NOTIF| N[Notification]
```

Ràng buộc duy nhất áp dụng cho ID của `Person`, `Project`, `Task`, `Request`, tên chuẩn của `Skill`, email `Account` và mã băm khóa phiên `AuthSession`. Dữ liệu mẫu giữ quan hệ `WORKED_ON`. Task gán mới dùng `WORK_ON`. Truy vấn lịch sử đọc được cả hai.

## Quy tắc nghiệp vụ

### Công suất và chọn đội

- `workloadHours` là số giờ của cả đội. Hệ thống chia đều cho số thành viên và số ngày làm việc từ thứ Hai đến thứ Sáu, tính cả ngày bắt đầu và kết thúc. Task chỉ nằm trong cuối tuần được chia theo ngày lịch. Hệ thống chưa tính ngày lễ.
- `capacity` là số giờ làm việc theo tuần, mặc định 40 giờ, tương đương 8 giờ mỗi ngày làm việc. Nếu hồ sơ có `available`, giá trị này là tỷ lệ trần công suất được phép dùng. Màn hình hồ sơ hiển thị công suất còn lại trong ngày hiện tại.
- Khi gợi ý, phân công hoặc đổi lịch của task đang chạy, hệ thống cộng các phần tải theo ngày của task đang chạy có lịch chồng lấn và so với công suất cho phép. Kiểm tra ở ngày có tải cao nhất. Task đã lưu trữ hoặc lịch không trùng không giữ chỗ.
- Đề xuất chỉ dùng ứng viên đủ công suất và có kỹ năng liên quan. Bộ tối ưu chọn đúng số người và tính điểm theo độ ưu tiên, mức yêu cầu, mức sở hữu và hệ số tương đương. Đội tiết kiệm phải đạt ít nhất 60% khi có nghiệm. Chi phí ước tính bằng tổng đơn giá thành viên nhân với số giờ mỗi người.
- Giao dịch gán đội khóa các nhân viên theo thứ tự ID và đọc lại lịch trước khi ghi. Nếu hai PM đồng thời gán các task chồng lấn, lần ghi sau sẽ dùng công suất mới nhất.

Khi PM chọn **Find Teams**, dịch vụ lấy ứng viên có kỹ năng trực tiếp hoặc tương đương từ Neo4j, lọc theo công suất rồi giải bài toán MILP bằng PuLP và CBC. API trả về các phương án khả thi theo ba chiến lược **Best Coverage Team**, **Cost Effective Team** và **Balanced Team**, đồng thời lưu đề xuất vào các nút `Recommendation`. Có thể chạy bộ tối ưu từ dòng lệnh bằng `python team_optimizer.py <project_id>`.

### Task, điểm và lưu trữ

```mermaid
stateDiagram-v2
    [*] --> Planning
    Planning --> InProgress: Gán đội còn công suất
    InProgress --> Completed: Hoàn thành và cộng điểm một lần
    Planning --> Archived: Lưu trữ
    InProgress --> Archived: Lưu trữ
    Completed --> Archived: Lưu trữ
```

Trạng thái nghiệp vụ cuối cùng được giữ trên task. Thao tác xóa trong dashboard đặt `archivedAt` và ẩn bản ghi khỏi danh sách hoạt động. Lịch sử vẫn giữ dự án, task đã tham gia, đội và phản hồi. Lưu trữ dự án thực hiện tương tự với các task thuộc riêng dự án đó.

Hoàn thành task cộng điểm dựa trên độ khó và độ ưu tiên cho kỹ năng trực tiếp đã có. Duyệt chứng chỉ có thể cộng điểm cho kỹ năng PM chọn. Cả hai luồng giới hạn điểm ở 5 và dùng mức tăng thực tế cho biến động, phản hồi và thông báo. Gọi lại cùng thao tác hoàn thành hoặc duyệt không cộng điểm lần nữa.

### Gemini và lộ trình học

Backend gửi tên task, mô tả do PM nhập và danh sách kỹ năng chuẩn từ [từ điển kỹ năng](../data/reference/skill_ontology.csv) đến Gemini. Gemini trả dữ liệu theo schema. Backend đối chiếu tên với ontology, chuẩn hóa cách viết, bỏ kỹ năng ngoài danh sách và bỏ mục trùng. PM xem và chỉnh sửa gợi ý trước khi lưu yêu cầu kỹ năng vào đồ thị. PM có thể quản lý kỹ năng thủ công khi Gemini không khả dụng.

Lộ trình học dựa trên nhu cầu của task đang chạy, đội được đề xuất và kỹ năng có nhu cầu trên các task còn hoạt động. Một đề xuất có thể đi kèm mentor và khóa học. Giao diện phân biệt liên kết trực tiếp, tìm kiếm trong danh mục và tài nguyên tham khảo công khai. Khoá LMS có thể khai báo URL HTTPS của khoá trong `data/reference/courses.json`. Mục LMS thiếu URL dùng tài nguyên công khai theo kỹ năng.

## Thiết kế giao diện

- Ba màn hình dùng chung bảng màu với nền `#F8FAFC`, chữ `#1E293B` và nút chính `#2563EB`. Các giá trị được định nghĩa trong [theme.css](../static/common/theme.css).
- PM dùng điều hướng bên cạnh danh sách dự án trên desktop. Trên màn hình hẹp, điều hướng chuyển lên đầu và bảng công việc cuộn trong vùng riêng để giữ các cột nghiệp vụ. Hai cột của trợ lý AI xếp dọc trên điện thoại.
- Nhân viên có hai tab cho lịch sử dự án và lộ trình học. Phím mũi tên chuyển tab, Escape đóng menu học tập hoặc hộp thoại gửi chứng chỉ, sau đó đưa tiêu điểm về nút mở. Trạng thái gửi chứng chỉ được thông báo trong vùng trạng thái.
- Kích thước kiểm tra gồm 375, 768, 1024 và 1440 px. Thành phần dùng chung có chỉ báo tiêu điểm và giảm hiệu ứng chuyển động theo tùy chọn của hệ điều hành.

### Công cụ UI/UX

Bố cục dựa trên gợi ý từ UI/UX Pro Max. Từ thư mục dự án, chạy lệnh sau để tra cứu hệ thống thiết kế cho dashboard. [Hướng dẫn công cụ](../.agents/skills/ui-ux-pro-max/SKILL.md), [Nguồn và phiên bản](../.agents/skills/ui-ux-pro-max/UPSTREAM.md)

```powershell
python .\.agents\skills\ui-ux-pro-max\scripts\search.py "internal workforce dashboard accessible light" --design-system --density 7 -p SkillGraph
```

## Tiêu chí nghiệm thu

| Hạng mục | Kết quả cần đạt |
| --- | --- |
| Đăng nhập và quyền | Mật khẩu sai bị từ chối. Employee chỉ đọc được hồ sơ của mình. PM truy cập được dashboard quản lý. |
| Giao việc | Task vượt công suất bị từ chối, kể cả khi có hai yêu cầu đồng thời. Task ở lịch khác có thể được gán. |
| Hoàn thành | Trạng thái và tiến độ cập nhật, gọi lại không cộng điểm hai lần. Điểm và biến động phản ánh mức tăng thực tế, với trần 5. |
| Lưu trữ | Task và dự án đã lưu trữ rời danh sách hoạt động. Employee vẫn xem được lịch sử, phản hồi và trạng thái trước khi lưu trữ. |
| Chứng chỉ | Employee gửi PDF, PM tải và duyệt hoặc từ chối, Employee nhận thông báo. |
| Lộ trình học | Các tab hiển thị khoảng cách kỹ năng, mentor và đích mở của khóa học hoặc tài nguyên tương ứng. |
| Gemini | Phản hồi hợp lệ được chuẩn hóa. Nếu nhà cung cấp không khả dụng, giao diện báo lỗi và cho phép thêm thủ công. |
| Vận hành | `/health` kiểm tra Neo4j, dữ liệu được lưu trong volume và có thể phục hồi từ dump đã xác minh. |

Xem [hướng dẫn chạy thử](../README.md#chạy-thử-trên-máy), [cấu hình kiểm thử tích hợp](../CONTRIBUTING.md#kiểm-thử-tích-hợp) và [bộ kiểm thử](../tests/test_app.py).
