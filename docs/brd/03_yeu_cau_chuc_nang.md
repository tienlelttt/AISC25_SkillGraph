# 3. Yêu cầu chức năng

[← Mục lục](README.md)

## 3.1 Danh sách yêu cầu

| Mã | Yêu cầu | Use case | API hoặc lệnh | Trạng thái |
| --- | --- | --- | --- | --- |
| FR-01 | Đăng nhập, đăng xuất, mở đúng trang theo vai trò | UC01 | `POST /api/v1/login`, `GET /api/v1/session`, `POST /api/v1/logout` | Có |
| FR-02 | Tạo tài khoản, đặt lại mật khẩu, khóa tài khoản trên web | UC02 | `GET`, `POST /api/admin/accounts`, `PUT /api/admin/accounts/password`, `PUT /api/admin/accounts/status` | Có |
| FR-03 | Tạo dự án kèm task, xem danh sách và tiến độ, lưu trữ dự án | UC03 | `POST /api/createProject`, `GET /api/projects`, `DELETE /api/project/{project_id}` | Có |
| FR-04 | Chỉ hiển thị dự án của PM đang đăng nhập | UC03 | `GET /api/projects` | Có |
| FR-05 | Xem PM, nhân viên của mọi dự án và chuyển dự án sang PM khác | UC04 | `GET /api/admin/projects`, `PUT /api/admin/projects/{project_id}/manager` | Có |
| FR-06 | Thêm, xem, sửa, lưu trữ task | UC05 | `GET /api/project/{project_id}/tasks`, `POST /api/project/{project_id}/addTask`, `GET`, `PUT`, `DELETE /api/task/{task_id}`, `GET /api/task/{task_id}/details_view` | Có |
| FR-07 | Hoàn thành task và cộng điểm kỹ năng | UC06 | `POST /api/task/{task_id}/complete` | Có |
| FR-08 | Thêm, sửa, xóa yêu cầu kỹ năng | UC07 | `GET /api/task/{task_id}/skills`, `POST /api/task/{task_id}/skill`, `DELETE /api/task/{task_id}/skill/{skill_name}`, `POST /api/task/{task_id}/save_skills_bulk` | Có |
| FR-09 | Gợi ý kỹ năng từ mô tả bằng Gemini | UC07 | `POST /api/task/{task_id}/chat_analyze` | Có |
| FR-10 | Đề xuất tối đa ba đội | UC08 | `GET`, `POST /api/task/{task_id}/recommend_teams` | Có |
| FR-11 | Giao đội đã chọn | UC08 | `POST /api/task/{task_id}/assign_team` | Có |
| FR-12 | Cảnh báo khi chi phí ước tính vượt ngân sách | UC08 | `POST /api/task/{task_id}/recommend_teams` | Có |
| FR-13 | Đổi thành viên khi task đang chạy | UC09 | `GET /api/task/{task_id}/replacements/{employee_id}`, `POST /api/task/{task_id}/replace_member` | Có |
| FR-14 | Thêm, sửa, nhập CSV, ngừng hoạt động nhân viên trên web | UC10 | `GET`, `POST /api/admin/employees`, `PUT /api/admin/employees/{employee_id}`, `POST /api/admin/employees/import`, `PUT /api/admin/employees/{employee_id}/status` | Có |
| FR-15 | Xem, lọc danh sách nhân viên | UC11 | `GET /api/employees`, `GET /api/filters` | Có |
| FR-16 | Xem hồ sơ, kỹ năng, lịch sử dự án, thông báo | UC12 | `GET /api/v1/employees/{employee_id}`, `GET /api/v1/employees/{employee_id}/skills`, `GET /api/v1/employees/{employee_id}/project-history`, `GET /api/notifications/{personId}/unread`, `POST /api/notifications/{personId}` | Có |
| FR-17 | Gửi chứng chỉ kèm PDF | UC13 | `POST /api/request-certification` | Có |
| FR-18 | Xem minh chứng, duyệt hoặc từ chối chứng chỉ | UC14 | `GET /api/pending-requests`, `GET /api/requests/{request_id}/evidence`, `POST /api/process-request` | Có |
| FR-19 | Xem kỹ năng còn thiếu, khóa học, người hướng dẫn | UC15 | `GET /api/v1/employees/{employee_id}/learning-path` | Có |
| FR-20 | Tạo schema, nạp dữ liệu mẫu, sao lưu, kiểm tra dịch vụ | UC16 | `manage_db.py init`, `manage_db.py seed`, `scripts/backup_db.ps1`, `GET /health` | Có |

## 3.2 Đặc tả use case

Sơ đồ tổng quát và sơ đồ luồng nằm ở [Sơ đồ](04_so_do.md).

### Module Tài khoản

#### UC01 Đăng nhập, đăng xuất

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Mọi vai trò |
| Trạng thái | Có |
| Mô tả | Vào hệ thống bằng email và mật khẩu. |
| Tiền điều kiện | Đã có tài khoản. |
| Luồng chính | 1. Người dùng nhập email và mật khẩu.<br>2. Hệ thống kiểm tra mật khẩu, tạo phiên 8 giờ.<br>3. Hệ thống mở trang theo vai trò.<br>4. Khi đăng xuất, hệ thống xóa phiên. |
| Ngoại lệ | Sai email hoặc mật khẩu: báo một lỗi chung (401). Sai 5 lần: chặn đến hết 15 phút kể từ lần sai đầu (429). Phiên hết hạn: yêu cầu đăng nhập lại. |
| Hậu điều kiện | Có phiên hợp lệ, hoặc phiên đã bị xóa. |
| Quy tắc | BR-01 đến BR-04 |

#### UC02 Quản lý tài khoản

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Trạng thái | Có |
| Mô tả | Tạo, đặt lại mật khẩu, khóa hoặc mở tài khoản. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Luồng chính | 1. Admin chọn vai trò, nhập email và tên. Với Employee, chọn hồ sơ nhân viên.<br>2. Hệ thống kiểm tra email và hồ sơ.<br>3. Hệ thống lưu tài khoản và hủy phiên cũ nếu đặt lại mật khẩu hoặc khóa. |
| Ngoại lệ | Email đã dùng, email không khớp hồ sơ, mật khẩu ngắn hơn 12 ký tự: không lưu. |
| Hậu điều kiện | Tài khoản sẵn sàng hoặc đã bị khóa. |
| Quy tắc | BR-01 đến BR-03, BR-06 |

### Module Dự án

#### UC03 Quản lý dự án

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Tạo dự án, xem tiến độ và lưu trữ. |
| Tiền điều kiện | PM đã đăng nhập. |
| Luồng chính | 1. PM nhập tên, khách hàng, mô tả, ngày, ngân sách và có thể thêm task.<br>2. Hệ thống lưu dự án và ghi PM là người phụ trách.<br>3. PM xem trạng thái và tiến độ trong danh sách.<br>4. Khi cần, PM lưu trữ dự án. |
| Ngoại lệ | Thiếu trường bắt buộc, task chưa có tên hoặc ngày sai: không lưu. Dự án của PM khác: từ chối. |
| Hậu điều kiện | Dự án có trong danh sách, hoặc đã lưu trữ cùng task của nó. |
| Quy tắc | BR-07, BR-10 đến BR-12, BR-17 |

#### UC04 Chuyển PM phụ trách

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Trạng thái | Có |
| Mô tả | Giao dự án cho PM khác, ví dụ khi PM nghỉ việc. |
| Tiền điều kiện | Dự án chưa lưu trữ, PM mới đang hoạt động. |
| Luồng chính | 1. Admin mở danh sách dự án, xem PM và nhân viên của từng dự án.<br>2. Admin chọn dự án và PM mới.<br>3. Hệ thống đổi người phụ trách. |
| Ngoại lệ | PM mới bị khóa: không lưu. |
| Hậu điều kiện | PM mới thấy dự án, PM cũ không còn thấy. |
| Quy tắc | BR-07, BR-08 |

#### UC05 Quản lý task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Thêm, sửa, lưu trữ task trong dự án. |
| Tiền điều kiện | Dự án chưa lưu trữ. |
| Luồng chính | 1. PM nhập tên, số người, số giờ, độ khó và ngày.<br>2. Hệ thống lưu task ở `Planning`.<br>3. PM mở chi tiết để sửa hoặc lưu trữ. |
| Ngoại lệ | Đổi số người sau khi giao đội: từ chối (409). Lịch mới làm thành viên quá công suất: từ chối (409). Task ngoài thời gian dự án: từ chối (422). Task đã `Completed`: không sửa được (409). |
| Hậu điều kiện | Task được cập nhật. Đề xuất đội cũ bị xóa nếu task còn `Planning`. |
| Quy tắc | BR-10, BR-13 đến BR-19 |

#### UC06 Hoàn thành task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Kết thúc task và cộng điểm kỹ năng cho đội. |
| Tiền điều kiện | Task ở `In-Progress` và có đội. |
| Luồng chính | 1. PM bấm **Done Task** và xác nhận.<br>2. Hệ thống tính điểm theo độ khó và độ ưu tiên.<br>3. Hệ thống cộng điểm, ghi phản hồi, ngày hoàn thành và chuyển task sang `Completed`. |
| Ngoại lệ | Task còn `Planning`: từ chối (409). Task đã `Completed`: báo đã xong, không cộng lại. |
| Hậu điều kiện | Điểm và lịch sử của thành viên được cập nhật. |
| Quy tắc | BR-13, BR-35 đến BR-38 |

### Module AI

#### UC07 Xác định kỹ năng cho task

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Chọn kỹ năng, mức và độ ưu tiên mà task cần. |
| Tiền điều kiện | Task ở `Planning`. |
| Luồng chính | 1. PM mô tả công việc cho trợ lý AI hoặc tự thêm tên kỹ năng.<br>2. Hệ thống gửi tên task và mô tả tới Gemini, bỏ kỹ năng ngoài từ điển.<br>3. PM chỉnh mức, độ ưu tiên và bỏ kỹ năng thừa.<br>4. PM bấm **Done**, hệ thống lưu. |
| Ngoại lệ | Gemini lỗi (502) hoặc chưa cấu hình (503): PM thêm bằng tay. Task không còn `Planning`: từ chối (409). |
| Hậu điều kiện | Yêu cầu kỹ năng mới thay bộ cũ, đề xuất đội cũ bị xóa. Nút **Find Teams** chỉ bật khi mọi thay đổi đã lưu. |
| Quy tắc | BR-14, BR-15, BR-21 đến BR-24 |

### Module Phân công

#### UC08 Tìm và giao đội

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Chọn đội phù hợp cho task. |
| Tiền điều kiện | Task ở `Planning`, mọi thay đổi kỹ năng đã lưu và có ít nhất một kỹ năng với độ ưu tiên lớn hơn 0. |
| Luồng chính | 1. PM bấm **Find Teams**.<br>2. Hệ thống lọc ứng viên theo kỹ năng và công suất, rồi tối ưu theo ba chiến lược.<br>3. Hệ thống hiển thị tối đa ba đội với điểm khớp, chi phí mỗi giờ, chi phí ước tính và cảnh báo nếu vượt ngân sách.<br>4. PM chọn đội và xác nhận.<br>5. Hệ thống kiểm tra lại công suất, giao đội và chuyển task sang `In-Progress`. |
| Ngoại lệ | Chưa có kỹ năng cần thiết hoặc đội sai số người: từ chối (422). Không đủ ứng viên: không có đội. Có người vừa hết công suất: từ chối (409). Bộ tối ưu không kịp chạy xong: báo lỗi (503). |
| Hậu điều kiện | Đội được giao, giờ của thành viên được giữ chỗ. |
| Quy tắc | BR-20, BR-25 đến BR-32 |

#### UC09 Đổi thành viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Thay một người trong đội của task đang chạy. |
| Tiền điều kiện | Task ở `In-Progress`, thuộc dự án của PM. |
| Luồng chính | 1. PM chọn người cần thay.<br>2. Hệ thống tìm người có kỹ năng liên quan và đủ giờ trong các ngày còn lại.<br>3. PM chọn người mới và xác nhận.<br>4. Hệ thống kiểm tra lại công suất, ghi ngày rời đội của người cũ và thêm người mới. |
| Ngoại lệ | Không có ứng viên: báo cho PM. Người mới vừa hết công suất: từ chối, giữ nguyên đội. |
| Hậu điều kiện | Đội vẫn đủ số người, lịch sử người cũ còn nguyên. |
| Quy tắc | BR-33, BR-34 |

### Module Nhân viên

#### UC10 Quản lý nhân viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Admin |
| Trạng thái | Có |
| Mô tả | Thêm, sửa, nhập hàng loạt, ngừng hoạt động nhân viên. |
| Tiền điều kiện | Admin đã đăng nhập. |
| Luồng chính | 1. Admin điền biểu mẫu, tải tệp CSV hoặc chọn ngừng hoạt động.<br>2. Hệ thống kiểm tra dữ liệu, email trùng và task đang chạy.<br>3. Hệ thống lưu hồ sơ. Nếu ngừng hoạt động, khóa tài khoản của người đó. |
| Ngoại lệ | Dữ liệu sai: báo dòng lỗi, không lưu gì. Còn task đang chạy: yêu cầu PM đổi thành viên trước. |
| Hậu điều kiện | Hồ sơ được cập nhật trong Neo4j. |
| Quy tắc | BR-43 đến BR-46 |

#### UC11 Xem danh sách nhân viên

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Lọc nhân viên theo kỹ năng, phòng ban và công suất còn lại. |
| Tiền điều kiện | PM đã đăng nhập. |
| Luồng chính | 1. PM mở **Employee Hub**.<br>2. PM lọc danh sách và xem thông tin nhân viên. |
| Ngoại lệ | Không có kết quả: hiển thị danh sách trống. |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-05, BR-09 |

#### UC12 Xem hồ sơ năng lực

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Trạng thái | Có |
| Mô tả | Xem thông tin, kỹ năng, lịch sử dự án và thông báo của mình. |
| Tiền điều kiện | Employee đã đăng nhập. |
| Luồng chính | 1. Hệ thống hiển thị hồ sơ, điểm kỹ năng và biến động gần nhất.<br>2. Hệ thống hiển thị thông báo mới và danh sách thông báo cũ.<br>3. Employee mở **Project history** để xem task và phản hồi. |
| Ngoại lệ | Mở hồ sơ của người khác: từ chối (403). |
| Hậu điều kiện | Thông báo mới được đánh dấu đã đọc. |
| Quy tắc | BR-05, BR-41 |

#### UC13 Gửi chứng chỉ

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Trạng thái | Có |
| Mô tả | Nộp chứng chỉ để được ghi nhận. |
| Tiền điều kiện | Employee đã đăng nhập, có tệp PDF. |
| Luồng chính | 1. Employee mở **Submit certification**, nhập tên và chọn tệp.<br>2. Hệ thống kiểm tra tệp và tạo yêu cầu `Pending`. |
| Ngoại lệ | Không phải PDF: từ chối (422). Quá 5 MiB: từ chối (413). |
| Hậu điều kiện | Yêu cầu chờ PM xử lý. |
| Quy tắc | BR-39 |

#### UC14 Duyệt chứng chỉ

| Mục | Nội dung |
| --- | --- |
| Tác nhân | PM |
| Trạng thái | Có |
| Mô tả | Xem minh chứng, duyệt hoặc từ chối. |
| Tiền điều kiện | Có yêu cầu `Pending`. |
| Luồng chính | 1. PM mở danh sách chờ duyệt và tải minh chứng.<br>2. PM chọn duyệt kèm kỹ năng và số điểm, hoặc từ chối.<br>3. Hệ thống lưu quyết định, cập nhật hồ sơ và tạo thông báo. |
| Ngoại lệ | Yêu cầu đã có quyết định khác: từ chối (409). Kỹ năng không tồn tại: từ chối (422). |
| Hậu điều kiện | Yêu cầu ở `Approved` hoặc `Rejected`. |
| Quy tắc | BR-37, BR-38, BR-40 đến BR-42 |

### Module Lộ trình học

#### UC15 Xem lộ trình học

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Employee |
| Trạng thái | Có |
| Mô tả | Biết kỹ năng nên học và học ở đâu. |
| Tiền điều kiện | Employee đã đăng nhập. |
| Luồng chính | 1. Employee mở **My learning path**.<br>2. Hệ thống tìm kỹ năng thiếu theo ba nhóm và bỏ mục trùng.<br>3. Hệ thống ghép khóa học và người hướng dẫn cho từng kỹ năng. |
| Ngoại lệ | Không thiếu kỹ năng: hiển thị danh sách trống. |
| Hậu điều kiện | Không thay đổi dữ liệu. |
| Quy tắc | BR-47 đến BR-49 |

### Module Dữ liệu

#### UC16 Vận hành dữ liệu

| Mục | Nội dung |
| --- | --- |
| Tác nhân | Người vận hành |
| Trạng thái | Có |
| Mô tả | Chuẩn bị, kiểm tra và sao lưu Neo4j. |
| Tiền điều kiện | Có quyền trên máy chủ. |
| Luồng chính | 1. Tạo schema, nạp dữ liệu mẫu hoặc nhập nhân viên.<br>2. Kiểm tra `/health`.<br>3. Sao lưu định kỳ theo [hướng dẫn vận hành](../van-hanh.md#sao-lưu-và-phục-hồi). |
| Ngoại lệ | Dữ liệu sai: lệnh dừng, không lưu gì. |
| Hậu điều kiện | Dữ liệu sẵn sàng, có bản sao lưu. |
| Quy tắc | BR-44 |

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
| Lộ trình học | Hiển thị kỹ năng thiếu, người hướng dẫn và liên kết khóa học mở được. | Có |
| Gemini | Khi Gemini lỗi, giao diện báo lỗi và PM vẫn thêm được kỹ năng bằng tay. | Có |
| Vận hành | `/health` phản ánh trạng thái Neo4j. Dữ liệu phục hồi được từ bản sao lưu đã kiểm tra. | Có |

"Có" nghĩa là chức năng đã có trong mã, chưa phải kết quả nghiệm thu. Kiểm thử tự động nằm ở [tests/test_app.py](../../tests/test_app.py), cách cấu hình ở [Kiểm thử tích hợp](../../CONTRIBUTING.md#kiểm-thử-tích-hợp).

[← Quy tắc nghiệp vụ](02_quy_tac_nghiep_vu.md) · [Mục lục](README.md) · [Sơ đồ →](04_so_do.md)
