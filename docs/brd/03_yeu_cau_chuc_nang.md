# 3. Yêu cầu chức năng

[← Mục lục](README.md)

## 3.1 Danh sách yêu cầu

| Mã | Yêu cầu | Use case | API hoặc lệnh | Trạng thái |
| --- | --- | --- | --- | --- |
| FR-01 | Đăng nhập, đăng xuất, mở đúng trang theo vai trò | UC01 | `POST /api/v1/login`, `GET /api/v1/session`, `POST /api/v1/logout` | Có |
| FR-02 | Xem, tìm và lọc danh sách tài khoản | UC02 | `GET /api/admin/accounts` | Có |
| FR-03 | Tạo tài khoản, đặt lại mật khẩu, khóa và mở khóa | UC03 | `POST /api/admin/accounts`, `PUT /api/admin/accounts/password`, `PUT /api/admin/accounts/status` | Có |
| FR-04 | Admin xem PM, thành viên và tiến độ của mọi dự án, tìm và lọc | UC04 | `GET /api/admin/projects` | Có |
| FR-05 | PM xem, tìm và lọc dự án của mình, không thấy dự án của PM khác | UC04 | `GET /api/projects` | Có |
| FR-06 | Tạo dự án kèm task, xem chi tiết, lưu trữ dự án | UC05 | `POST /api/createProject`, `GET /api/project/{project_id}/tasks`, `DELETE /api/project/{project_id}` | Có |
| FR-07 | Giao hoặc chuyển dự án cho một PM | UC06 | `GET /api/admin/accounts`, `PUT /api/admin/projects/{project_id}/manager` | Có |
| FR-08 | Thêm, xem, sửa, lưu trữ task | UC07 | `POST /api/project/{project_id}/addTask`, `GET`, `PUT`, `DELETE /api/task/{task_id}`, `GET /api/task/{task_id}/details_view` | Có |
| FR-09 | Hoàn thành task và cộng điểm kỹ năng | UC08 | `POST /api/task/{task_id}/complete` | Có |
| FR-10 | Thêm, chỉnh, bỏ yêu cầu kỹ năng rồi lưu cả bộ | UC09 | `GET /api/task/{task_id}/skills`, `POST /api/task/{task_id}/save_skills_bulk` | Có |
| FR-11 | Gợi ý kỹ năng từ mô tả bằng Gemini | UC10 | `POST /api/task/{task_id}/chat_analyze` | Có |
| FR-12 | Đề xuất tối đa ba đội | UC11 | `POST /api/task/{task_id}/recommend_teams` | Có |
| FR-13 | Cảnh báo khi chi phí ước tính vượt ngân sách | UC11 | `POST /api/task/{task_id}/recommend_teams` | Có |
| FR-14 | Giao đội đã chọn | UC11 | `POST /api/task/{task_id}/assign_team` | Có |
| FR-15 | Đổi thành viên khi task đang chạy | UC12 | `GET /api/task/{task_id}/replacements/{employee_id}`, `POST /api/task/{task_id}/replace_member` | Có |
| FR-16 | Admin xem, tìm và lọc mọi nhân viên | UC13 | `GET /api/admin/employees` | Có |
| FR-17 | PM xem, tìm, lọc nhân viên đang hoạt động và mở hồ sơ | UC13 | `GET /api/employees`, `GET /api/filters` | Có |
| FR-18 | Thêm và sửa hồ sơ nhân viên | UC14 | `POST /api/admin/employees`, `PUT /api/admin/employees/{employee_id}` | Có |
| FR-19 | Nhập nhân viên và điểm kỹ năng từ tệp CSV | UC15 | `POST /api/admin/employees/import` | Có |
| FR-20 | Ngừng hoặc mở lại hoạt động của nhân viên | UC16 | `PUT /api/admin/employees/{employee_id}/status` | Có |
| FR-21 | Xem hồ sơ, điểm kỹ năng, lịch sử dự án của mình | UC17 | `GET /api/v1/employees/{employee_id}`, `GET /api/v1/employees/{employee_id}/skills`, `GET /api/v1/employees/{employee_id}/project-history` | Có |
| FR-22 | Đếm thông báo chưa đọc, xem và đánh dấu đã đọc | UC18 | `GET /api/notifications/{personId}/unread`, `POST /api/notifications/{personId}` | Có |
| FR-23 | Gửi chứng chỉ kèm PDF | UC19 | `POST /api/request-certification` | Có |
| FR-24 | Xem minh chứng, duyệt hoặc từ chối chứng chỉ | UC20 | `GET /api/pending-requests`, `GET /api/requests/{request_id}/evidence`, `POST /api/process-request` | Có |
| FR-25 | Xem kỹ năng còn thiếu theo ba nhóm ưu tiên | UC21 | `GET /api/v1/employees/{employee_id}/learning-path` | Có |
| FR-26 | Xem mentor của từng kỹ năng và mở email liên hệ | UC22 | `GET /api/v1/employees/{employee_id}/learning-path` | Có |
| FR-27 | Xem khóa học nội bộ, khóa học bên ngoài và mở liên kết | UC23 | `GET /api/v1/employees/{employee_id}/learning-path` | Có |
| FR-28 | Tạo schema, nạp dữ liệu, tạo Admin đầu tiên, gán dự án chưa có PM | UC24 | `manage_db.py init`, `seed`, `employees`, `account`, `projects` | Có |
| FR-29 | Sao lưu, phục hồi và kiểm tra dịch vụ | UC24 | `scripts/backup_db.ps1`, `neo4j-admin database load`, `GET /health` | Có |

Ba API sau có trong mã nhưng chưa màn hình nào dùng: `POST /api/task/{task_id}/skill`, `DELETE /api/task/{task_id}/skill/{skill_name}` và `GET /api/task/{task_id}/recommend_teams`.

## 3.2 Đặc tả use case

Hệ thống có 24 use case, chia thành 7 nhóm. Tất cả đã có trong mã. Mỗi use case có một sơ đồ hoạt động và một sơ đồ tuần tự ở [Sơ đồ](04_so_do.md).

### Nhóm Tài khoản

#### UC01 Đăng nhập, đăng xuất

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Mọi vai trò |
| Mô tả | Vào hệ thống bằng email và mật khẩu, rời hệ thống khi xong việc. |
| Tiền điều kiện | Đã có tài khoản. |
| Luồng chính | 1. Người dùng nhập email, mật khẩu và bấm **Sign In**.<br>2. Hệ thống đếm số lần sai, đối chiếu mật khẩu và tạo phiên 8 giờ.<br>3. Hệ thống mở trang theo vai trò.<br>4. Khi người dùng bấm **Logout**, hệ thống xóa phiên và mở lại trang đăng nhập. |
| Ngoại lệ | Sai email, sai mật khẩu hoặc tài khoản bị khóa: báo một lỗi chung (401). Sai 5 lần với cùng email và địa chỉ IP: chặn đến hết 15 phút kể từ lần sai đầu (429), kể cả khi nhập đúng. Phiên hết hạn: yêu cầu đăng nhập lại. |
| Hậu điều kiện | Có phiên hợp lệ, hoặc phiên đã bị xóa. |
| Quy tắc | BR-01, BR-03, BR-04 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc01-đăng-nhập-đăng-xuất) |

#### UC02 Tra cứu tài khoản

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Tìm tài khoản và xem trạng thái của tài khoản. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Luồng chính | 1. Admin mở **Accounts**.<br>2. Hệ thống hiển thị tên, email, vai trò, trạng thái và số dự án của từng PM.<br>3. Admin nhập từ khóa, lọc theo vai trò hoặc trạng thái.<br>4. Hệ thống lọc ngay trên danh sách đã tải. |
| Ngoại lệ | Không tải được: báo lỗi kèm nút **Try again**. Không có tài khoản khớp: hiển thị `No accounts match.` |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-01, BR-06 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc02-tra-cứu-tài-khoản) |

#### UC03 Quản lý tài khoản

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Tạo tài khoản, đặt lại mật khẩu, khóa hoặc mở khóa. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Các luồng | 1. Tạo: Admin bấm **Add account**, chọn vai trò, nhập tên, email và mật khẩu. Với Employee, Admin chọn hồ sơ nhân viên, hệ thống lấy email từ hồ sơ.<br>2. Đặt lại mật khẩu: Admin nhập mật khẩu mới, hệ thống lưu và hủy mọi phiên của tài khoản.<br>3. Khóa: Admin xác nhận, hệ thống ghi người khóa, thời điểm khóa và xóa phiên.<br>4. Mở khóa: hệ thống bỏ trạng thái khóa. |
| Ngoại lệ | Email đã dùng, email không khớp hồ sơ, mật khẩu ngắn hơn 12 ký tự: không lưu (422). Đặt lại mật khẩu cho nhân viên đã ngừng hoạt động: từ chối (422). Admin tự khóa mình: từ chối (409). Mở khóa khi nhân viên đang ngừng hoạt động: từ chối (409). |
| Hậu điều kiện | Tài khoản được tạo, đổi mật khẩu, bị khóa hoặc mở khóa. |
| Quy tắc | BR-01 đến BR-03, BR-06, BR-45 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc03-quản-lý-tài-khoản) |

### Nhóm Dự án

#### UC04 Tra cứu dự án

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin, PM |
| Mô tả | Xem danh sách dự án, tiến độ và người tham gia. |
| Tiền điều kiện | Đã đăng nhập bằng tài khoản Admin hoặc PM. |
| Luồng chính | 1. Người dùng mở **Projects**.<br>2. Admin thấy mọi dự án chưa lưu trữ kèm PM, thành viên và số task đã xong. PM chỉ thấy dự án của mình kèm trạng thái và tiến độ.<br>3. Người dùng tìm theo từ khóa và lọc theo trạng thái. Admin lọc thêm dự án đã có hoặc chưa có PM. |
| Ngoại lệ | Không có dự án khớp: hiển thị `No projects match.` PM chưa có dự án: gợi ý tạo mới hoặc nhờ Admin giao. |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-07, BR-11, BR-12 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc04-tra-cứu-dự-án) |

#### UC05 Quản lý dự án

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Tạo dự án, xem các task và lưu trữ dự án. |
| Tiền điều kiện | PM đã đăng nhập. |
| Các luồng | 1. Tạo: PM bấm **Create New Project**, nhập tên, khách hàng, mô tả, ngày, ngân sách và có thể thêm task. Hệ thống lưu tất cả trong một giao dịch và ghi PM là người phụ trách.<br>2. Xem chi tiết: PM bấm **View Details** để xem các task chưa lưu trữ.<br>3. Lưu trữ: PM xác nhận **Archive**, hệ thống lưu trữ dự án và các task chỉ thuộc dự án đó. Dự án có task đang chạy vẫn lưu trữ được, giờ của thành viên được trả lại. |
| Ngoại lệ | Thiếu trường bắt buộc, ngày sai hoặc task ngoài thời gian dự án: không lưu gì (422). Dự án của PM khác: báo không tìm thấy (404). |
| Hậu điều kiện | Dự án có trong danh sách, hoặc đã lưu trữ cùng task của nó. |
| Quy tắc | BR-07, BR-10, BR-17, BR-18 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc05-quản-lý-dự-án) |

#### UC06 Chuyển PM phụ trách

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Giao dự án chưa có PM, hoặc chuyển dự án sang PM khác, ví dụ khi PM nghỉ việc. |
| Tiền điều kiện | Dự án chưa lưu trữ, có ít nhất một PM chưa bị khóa. |
| Luồng chính | 1. Admin bấm **Assign manager** hoặc **Change manager** ở dự án.<br>2. Hệ thống liệt kê các PM chưa bị khóa.<br>3. Admin chọn PM và bấm **Save**.<br>4. Hệ thống thay người phụ trách, lưu người chuyển và thời điểm chuyển. |
| Ngoại lệ | Chưa có PM nào: nhắc tạo tài khoản PM trước. PM vừa bị khóa: không lưu (422). |
| Hậu điều kiện | PM mới thấy dự án, PM cũ không còn thấy. |
| Quy tắc | BR-07, BR-08 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc06-chuyển-pm-phụ-trách) |

#### UC07 Quản lý task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Thêm, xem, sửa, lưu trữ task trong dự án. |
| Tiền điều kiện | Dự án chưa lưu trữ và thuộc PM. |
| Các luồng | 1. Thêm: PM bấm **Add Task**, nhập tên, số người, tổng số giờ, độ khó và ngày. Hệ thống lưu task ở `Planning`.<br>2. Xem: PM bấm **View Details**. Task `Planning` mở trang chọn kỹ năng, task khác mở trang chi tiết.<br>3. Sửa: PM đổi thông tin và bấm **Save Task**. Nếu task đang chạy và ngày hoặc số giờ thay đổi, hệ thống kiểm tra lại công suất của cả đội.<br>4. Lưu trữ: PM xác nhận **Archive**, task rời danh sách và lịch sử vẫn còn. |
| Ngoại lệ | Task ngoài thời gian dự án: từ chối (422). Task đã `Completed`: không sửa được (409). Đổi số người sau khi giao đội: từ chối (409). Lịch mới làm thành viên quá công suất: từ chối (409). |
| Hậu điều kiện | Task được cập nhật. Đề xuất đội cũ bị xóa nếu task còn `Planning` hoặc bị lưu trữ. |
| Quy tắc | BR-10, BR-13 đến BR-19 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc07-quản-lý-task) |

#### UC08 Hoàn thành task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Kết thúc task và cộng điểm kỹ năng cho đội. |
| Tiền điều kiện | Task ở `In-Progress` và có đội. |
| Luồng chính | 1. PM mở chi tiết task đang chạy, bấm **Done Task** và xác nhận. Task ở trạng thái khác không có nút này.<br>2. Hệ thống tính điểm theo độ khó và độ ưu tiên của kỹ năng.<br>3. Hệ thống cộng điểm cho thành viên còn trong đội, tối đa 5.<br>4. Hệ thống ghi phản hồi, ngày hoàn thành và chuyển task sang `Completed`. |
| Ngoại lệ | Task còn `Planning` hoặc chưa có đội: từ chối (409). Task đã `Completed`: báo đã xong, không cộng lại. |
| Hậu điều kiện | Điểm và lịch sử của thành viên được cập nhật, giờ của họ được trả lại. |
| Quy tắc | BR-13, BR-34 đến BR-38 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc08-hoàn-thành-task) |

### Nhóm Kỹ năng và AI

#### UC09 Xác định kỹ năng cho task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Chọn kỹ năng, mức và độ ưu tiên mà task cần. |
| Tiền điều kiện | Task ở `Planning` và thuộc dự án của PM. |
| Luồng chính | 1. PM mở task, hệ thống hiển thị kỹ năng đã lưu.<br>2. PM thêm kỹ năng bằng **Add**, sửa **Level**, **Priority** hoặc bỏ kỹ năng. Có thể dùng gợi ý của AI ở UC10.<br>3. Màn hình báo `not saved` và khóa nút **Find Teams**.<br>4. PM bấm **Save Skills** (hoặc **Update Skills** nếu task đã có kỹ năng), hệ thống chuẩn hóa tên theo từ điển và lưu cả bộ. |
| Ngoại lệ | Task không còn `Planning`: từ chối (409). Trùng tên kỹ năng: không lưu (422). |
| Hậu điều kiện | Bộ kỹ năng mới thay bộ cũ, đề xuất đội cũ bị xóa. **Find Teams** bật khi mọi thay đổi đã lưu và có kỹ năng với độ ưu tiên lớn hơn 0. |
| Quy tắc | BR-14, BR-15, BR-21 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc09-xác-định-kỹ-năng-cho-task) |

#### UC10 Gợi ý kỹ năng bằng AI

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM, Gemini API |
| Mô tả | Mở rộng UC09. Lấy gợi ý kỹ năng từ mô tả công việc. |
| Tiền điều kiện | Task ở `Planning`, máy chủ đã cấu hình khóa Gemini. |
| Luồng chính | 1. PM nhập mô tả công việc và gửi.<br>2. Hệ thống gửi tên task, mô tả và danh sách kỹ năng trong từ điển tới Gemini.<br>3. Hệ thống bỏ kỹ năng ngoài từ điển và kỹ năng trùng, rồi thêm gợi ý vào danh sách ở trạng thái chưa lưu.<br>4. PM chỉnh, bỏ bớt rồi bấm **Save Skills** như UC09. |
| Ngoại lệ | Chưa cấu hình Gemini (503), Gemini lỗi hoặc quá 20 giây (502): báo lỗi, giữ mô tả để thử lại, PM vẫn thêm kỹ năng bằng tay. |
| Hậu điều kiện | Gợi ý chỉ được lưu khi PM xác nhận. |
| Quy tắc | BR-21 đến BR-24 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc10-gợi-ý-kỹ-năng-bằng-ai) |

### Nhóm Phân công

#### UC11 Tìm và giao đội

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Chọn đội phù hợp cho task. |
| Tiền điều kiện | Task ở `Planning`, mọi thay đổi kỹ năng đã lưu và có ít nhất một kỹ năng với độ ưu tiên lớn hơn 0. |
| Luồng chính | 1. PM bấm **Find Teams**.<br>2. Hệ thống lọc ứng viên theo kỹ năng và công suất, rồi tối ưu theo ba chiến lược.<br>3. Hệ thống hiển thị tối đa ba đội với điểm khớp, chi phí mỗi giờ, chi phí ước tính và cảnh báo nếu vượt ngân sách.<br>4. PM chọn đội và bấm **Confirm & Assign Team**.<br>5. Hệ thống khóa task và nhân viên, kiểm tra lại, giao đội và chuyển task sang `In-Progress`. |
| Ngoại lệ | Chưa có kỹ năng cần thiết hoặc đội sai số người: từ chối (422). Không đủ ứng viên: không có đội. Có người vừa hết công suất: từ chối (409). Bộ tối ưu không kịp chạy xong: báo lỗi (503). |
| Hậu điều kiện | Đội được giao, giờ của thành viên được giữ chỗ. |
| Quy tắc | BR-13, BR-20, BR-25 đến BR-32 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc11-tìm-và-giao-đội) |

#### UC12 Đổi thành viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Thay một người trong đội của task đang chạy. |
| Tiền điều kiện | Task ở `In-Progress`, chưa quá ngày kết thúc, thuộc dự án của PM. |
| Luồng chính | 1. PM bấm **Replace** ở người cần thay.<br>2. Hệ thống tìm người có kỹ năng liên quan và đủ giờ trong các ngày còn lại.<br>3. PM chọn người mới và xác nhận.<br>4. Hệ thống kiểm tra lại, ghi ngày rời đội của người cũ và thêm người mới từ hôm nay. |
| Ngoại lệ | Task không chạy hoặc đã quá hạn: từ chối (409). Không có ứng viên: báo cho PM. Người mới vừa hết công suất: từ chối, giữ nguyên đội (409). |
| Hậu điều kiện | Đội vẫn đủ số người, lịch sử của người cũ còn nguyên. |
| Quy tắc | BR-33, BR-34 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc12-đổi-thành-viên) |

### Nhóm Nhân viên

#### UC13 Tra cứu nhân viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin, PM |
| Mô tả | Tìm nhân viên và xem năng lực, lịch trống. |
| Tiền điều kiện | Đã đăng nhập bằng tài khoản Admin hoặc PM. |
| Luồng chính | 1. Admin mở **Employees**, thấy mọi nhân viên, tìm theo từ khóa, lọc theo trạng thái và phòng ban.<br>2. PM mở **Employee Hub**, thấy người đang hoạt động, tìm theo từ khóa, lọc theo kỹ năng, phòng ban và lịch trống.<br>3. PM bấm tên nhân viên để xem thông tin, chứng chỉ và đồ thị kỹ năng. |
| Ngoại lệ | Không có người khớp: hiển thị `No employees match.` |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-05, BR-09, BR-45 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc13-tra-cứu-nhân-viên) |

#### UC14 Quản lý hồ sơ nhân viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Thêm nhân viên mới hoặc sửa hồ sơ đã có. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Các luồng | 1. Thêm: Admin bấm **Add employee**, nhập mã, tên, email, đơn giá và thông tin khác.<br>2. Sửa: Admin bấm **Edit**. Mã nhân viên và chứng chỉ không sửa ở đây.<br>3. Hệ thống kiểm tra dữ liệu, email trùng và lưu hồ sơ.<br>4. Nếu email đổi, hệ thống đổi email đăng nhập của nhân viên theo hồ sơ. |
| Ngoại lệ | Trùng mã nhân viên: từ chối (409). Trùng email hoặc dữ liệu sai: không lưu (422). |
| Hậu điều kiện | Hồ sơ được cập nhật. Tài khoản, chứng chỉ và điểm kỹ năng được giữ. |
| Quy tắc | BR-02, BR-43 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc14-quản-lý-hồ-sơ-nhân-viên) |

#### UC15 Nhập nhân viên từ CSV

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Thêm hoặc cập nhật nhiều nhân viên cùng lúc. |
| Tiền điều kiện | Có tệp nhân viên dạng UTF-8, tệp điểm kỹ năng là tùy chọn. Mỗi tệp tối đa 2 MiB. |
| Luồng chính | 1. Admin bấm **Import CSV** và chọn tệp.<br>2. Hệ thống kiểm tra từng dòng, email trùng và mã nhân viên trong tệp kỹ năng.<br>3. Hệ thống lưu tất cả trong một giao dịch.<br>4. Hệ thống báo số dòng đã lưu và kỹ năng mới nằm ngoài từ điển để Admin soát chính tả. |
| Ngoại lệ | Tệp quá lớn: từ chối (413). Tệp nhân viên trống hoặc có một dòng sai: báo lỗi, không lưu gì từ cả hai tệp (422). |
| Hậu điều kiện | Hồ sơ được thêm hoặc cập nhật, điểm và chứng chỉ đã có được giữ nguyên. |
| Quy tắc | BR-43, BR-44 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc15-nhập-nhân-viên-từ-csv) |

#### UC16 Ngừng hoặc mở lại hoạt động

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Mô tả | Cho nhân viên nghỉ việc, hoặc nhận lại nhân viên cũ. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Các luồng | 1. Ngừng: Admin bấm **Deactivate** và xác nhận. Hệ thống kiểm tra task đang chạy, ghi thời điểm ngừng, khóa tài khoản và xóa phiên.<br>2. Mở lại: Admin bấm **Reactivate**. Hệ thống bỏ trạng thái ngừng.<br>3. Sau khi mở lại, Admin mở khóa tài khoản ở UC03 nếu nhân viên cần đăng nhập. |
| Ngoại lệ | Còn task đang chạy: từ chối và nêu tên task để PM đổi thành viên trước (409). |
| Hậu điều kiện | Người đã ngừng không còn trong danh sách ứng viên và mentor. Hồ sơ, lịch sử vẫn còn. |
| Quy tắc | BR-45, BR-46 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc16-ngừng-hoặc-mở-lại-hoạt-động) |

#### UC17 Xem hồ sơ năng lực

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Xem thông tin, chứng chỉ, điểm kỹ năng và lịch sử dự án của mình. |
| Tiền điều kiện | Employee đã đăng nhập. |
| Luồng chính | 1. Hệ thống hiển thị thông tin cá nhân, chứng chỉ, điểm kỹ năng và mức tăng gần nhất.<br>2. Hệ thống hiển thị **Project history** theo từng dự án, gồm cả task đã rời đội.<br>3. Employee mở từng task để xem kỹ năng và phản hồi. |
| Ngoại lệ | Mở hồ sơ của người khác: từ chối (403). Chưa có lịch sử: hiển thị `No project history yet.` |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-05, BR-34 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc17-xem-hồ-sơ-năng-lực) |

#### UC18 Xem thông báo

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Xem kết quả duyệt chứng chỉ. |
| Tiền điều kiện | Employee đã đăng nhập. |
| Luồng chính | 1. Hệ thống hiện số thông báo chưa đọc trên nút **Notifications**.<br>2. Employee bấm nút.<br>3. Hệ thống đánh dấu đã đọc mọi thông báo, hiển thị 50 thông báo mới nhất và làm nổi thông báo mới. |
| Ngoại lệ | Chưa có thông báo: hiển thị `No notifications yet.` Mở thông báo của người khác: từ chối (403). |
| Hậu điều kiện | Số chưa đọc về 0. Các thông báo vẫn được giữ. |
| Quy tắc | BR-41 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc18-xem-thông-báo) |

#### UC19 Gửi chứng chỉ

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Nộp chứng chỉ để được ghi nhận. |
| Tiền điều kiện | Employee đã đăng nhập, có tệp PDF. |
| Luồng chính | 1. Employee bấm **Submit certification**, nhập tên và chọn tệp.<br>2. Hệ thống kiểm tra dung lượng, đuôi tệp và nội dung PDF.<br>3. Hệ thống tạo yêu cầu `Pending` kèm tệp minh chứng. |
| Ngoại lệ | Không phải PDF: từ chối (422). Quá 5 MiB: từ chối (413). |
| Hậu điều kiện | Yêu cầu chờ PM xử lý. |
| Quy tắc | BR-39 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc19-gửi-chứng-chỉ) |

#### UC20 Duyệt chứng chỉ

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Mô tả | Xem minh chứng, duyệt hoặc từ chối. |
| Tiền điều kiện | Có yêu cầu `Pending`. |
| Luồng chính | 1. PM mở **Verifications** và tải minh chứng.<br>2. PM duyệt kèm 0 đến 5 điểm và kỹ năng được cộng, hoặc từ chối.<br>3. Hệ thống lưu quyết định, người duyệt và thời điểm duyệt.<br>4. Khi duyệt, hệ thống thêm chứng chỉ vào hồ sơ và cộng điểm nếu có.<br>5. Hệ thống tạo thông báo cho nhân viên. |
| Ngoại lệ | Yêu cầu đã có quyết định khác: từ chối (409). Gửi lại đúng quyết định cũ: báo thành công, không cộng điểm lần nữa. Có điểm nhưng thiếu kỹ năng, hoặc kỹ năng không tồn tại: từ chối (422). |
| Hậu điều kiện | Yêu cầu ở `Approved` hoặc `Rejected` và không đổi được nữa. |
| Quy tắc | BR-37, BR-38, BR-40 đến BR-42 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc20-duyệt-chứng-chỉ) |

### Nhóm Lộ trình học

#### UC21 Xem lộ trình học

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Biết kỹ năng nào nên học trước. |
| Tiền điều kiện | Employee đã đăng nhập. |
| Luồng chính | 1. Employee mở **My learning path**.<br>2. Hệ thống tìm kỹ năng thiếu theo ba nhóm: **Priority** (task đang làm), **Recommended** (task đang đề xuất nhân viên), **Strategic** (nhu cầu chung, tối đa 3).<br>3. Hệ thống bỏ mục trùng, hiển thị mức hiện tại, mức cần và khoảng cách. |
| Ngoại lệ | Không thiếu kỹ năng: vẫn hiển thị ba nhóm, mỗi nhóm có một câu báo trống riêng. |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-05, BR-47, BR-49 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc21-xem-lộ-trình-học) |

#### UC22 Xem và liên hệ mentor

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Mở rộng UC21. Tìm người có thể hướng dẫn một kỹ năng. |
| Tiền điều kiện | Lộ trình học có kỹ năng còn thiếu. |
| Luồng chính | 1. Employee mở menu của kỹ năng và chọn **Mentors**.<br>2. Hệ thống hiển thị tối đa 3 người cho mỗi kỹ năng, đều đang hoạt động và đạt mức cần, kèm mức và email.<br>3. Employee bấm **Contact**, trình duyệt mở ứng dụng email với địa chỉ người nhận. |
| Ngoại lệ | Không có người phù hợp: hiển thị `No mentors found for this skill.` |
| Hậu điều kiện | Hệ thống không gửi và không lưu thư. Employee tự soạn và gửi. |
| Quy tắc | BR-48 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc22-xem-và-liên-hệ-mentor) |

#### UC23 Xem khóa học đề xuất

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Mô tả | Mở rộng UC21. Tìm khóa học cho một kỹ năng. |
| Tiền điều kiện | Lộ trình học có kỹ năng còn thiếu. |
| Luồng chính | 1. Employee mở menu của kỹ năng, chọn **LMS courses** hoặc **External courses**.<br>2. Hệ thống hiển thị khóa học từ mức kế tiếp đến mức cần, kèm thời lượng và nguồn.<br>3. Employee bấm nút liên kết, trang mở ở tab mới. Tên nút cho biết nơi mở: **Open course** là trang khóa học, **Find course** là trang tìm kiếm, **Browse catalog** là danh mục khóa học, **Open public resource** là tài liệu công khai. |
| Ngoại lệ | Không có khóa học: báo không tìm thấy khóa thuộc loại đó. Khóa chưa có liên kết: hiển thị `Link unavailable`. |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-48 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc23-xem-khóa-học-đề-xuất) |

### Nhóm Dữ liệu

#### UC24 Vận hành dữ liệu

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Người vận hành |
| Mô tả | Chuẩn bị, kiểm tra, sao lưu và phục hồi Neo4j. |
| Tiền điều kiện | Có quyền trên máy chủ, đã cấu hình `.env.local`. |
| Các luồng | 1. Khởi tạo: chạy `init` để tạo schema, `seed` để nạp dữ liệu mẫu hoặc `employees` để nhập nhân viên thật.<br>2. Tạo tài khoản Admin đầu tiên bằng `account --admin`.<br>3. Gán các dự án chưa có PM bằng `projects --manager`.<br>4. Sao lưu: chạy `backup_db.ps1`. Script dừng Neo4j, ghi bản sao lưu kèm mã SHA-256 rồi khởi động lại.<br>5. Phục hồi: đối chiếu SHA-256, nạp vào volume mới, kiểm tra rồi mới chuyển ứng dụng sang.<br>6. Kiểm tra `/health`. |
| Ngoại lệ | Dữ liệu sai: lệnh dừng, không lưu gì. Neo4j không khả dụng: `/health` trả 503. |
| Hậu điều kiện | Dữ liệu sẵn sàng, có bản sao lưu. Các bước chi tiết nằm ở [hướng dẫn vận hành](../van-hanh.md#sao-lưu-và-phục-hồi). |
| Quy tắc | BR-01, BR-03, BR-07, BR-44 |
| Sơ đồ | [Hoạt động và tuần tự](04_so_do.md#uc24-vận-hành-dữ-liệu) |

## 3.3 Tiêu chí nghiệm thu

| Hạng mục | Kết quả cần đạt | Trạng thái |
| --- | --- | --- |
| Đăng nhập và quyền | Mật khẩu sai bị từ chối, sai nhiều lần bị chặn tạm thời. Employee chỉ đọc được hồ sơ của mình. | Có |
| Phạm vi của PM | Minh không thấy và không mở được dự án của Lan, kể cả bằng đường dẫn trực tiếp. | Có |
| Admin | Admin thấy PM và nhân viên của từng dự án. Admin thêm nhân viên và tài khoản trên web, nhân viên đó đăng nhập được. | Có |
| Giao đội | Task vượt công suất bị từ chối, kể cả khi hai PM giao cùng lúc. Task khác lịch vẫn giao được. | Có |
| Đổi thành viên | Người mới đủ công suất được nhận. Người cũ được trả giờ và còn lịch sử. | Có |
| Hoàn thành | Trạng thái và tiến độ cập nhật. Bấm lại không cộng điểm hai lần. Điểm không vượt 5. | Có |
| Lưu trữ | Dự án và task rời danh sách hoạt động. Employee vẫn xem được lịch sử và phản hồi. | Có |
| Chứng chỉ | Employee gửi PDF, PM tải và quyết định, Employee nhận thông báo. | Có |
| Lộ trình học | Hiển thị kỹ năng thiếu, mentor và liên kết khóa học mở được. | Có |
| Gemini | Khi Gemini lỗi, giao diện báo lỗi và PM vẫn thêm được kỹ năng bằng tay. | Có |
| Tra cứu | Tìm và lọc tài khoản, dự án, nhân viên cho kết quả đúng và báo rõ khi không có mục nào khớp. | Có |
| Nhập CSV | Tệp đúng được lưu hết, tệp có một dòng sai thì không lưu dòng nào. | Có |
| Ngừng và mở lại | Người còn task đang chạy không ngừng được. Người đã ngừng không đăng nhập được và không được gợi ý vào đội. | Có |
| Vận hành | `/health` phản ánh trạng thái Neo4j. Dữ liệu phục hồi được từ bản sao lưu đã kiểm tra. | Có |

"Có" nghĩa là chức năng đã có trong mã, chưa phải kết quả nghiệm thu. Kiểm thử tự động nằm ở [tests/test_app.py](../../tests/test_app.py), cách cấu hình ở [Kiểm thử tích hợp](../../CONTRIBUTING.md#kiểm-thử-tích-hợp).

[← Quy tắc nghiệp vụ](02_quy_tac_nghiep_vu.md) · [Mục lục](README.md) · [Sơ đồ →](04_so_do.md)
