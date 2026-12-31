# 2. Quy tắc nghiệp vụ

[← Mục lục](README.md)

Cột nguồn tính từ thư mục `skillgraph`.

## 2.1 Tài khoản và quyền

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-01 | Mỗi tài khoản có một vai trò: `Admin`, `Project Manager` hoặc `Employee`. Email không trùng và không phân biệt chữ hoa, chữ thường. | Có | `tools/database_admin.py` |
| BR-02 | Tài khoản Employee gắn với đúng một nhân viên, email phải trùng email trong hồ sơ. | Có | `tools/database_admin.py` |
| BR-03 | Mật khẩu dài 12 đến 256 ký tự, lưu bằng mã băm Argon2. Đặt lại mật khẩu sẽ hủy mọi phiên đang mở. | Có | `tools/database_admin.py` |
| BR-04 | Phiên có hạn 8 giờ. Đăng nhập sai chỉ nhận một thông báo chung, không cho biết email có tồn tại hay không. Sai 5 lần với cùng email và địa chỉ IP thì bị chặn đến hết 15 phút kể từ lần sai đầu. | Có | `api/auth.py` |
| BR-05 | Employee chỉ đọc được hồ sơ của mình. PM đọc được hồ sơ của mọi nhân viên, trừ lộ trình học. | Có | `api/auth.py` |
| BR-06 | Vai trò `Admin` quản lý nhân viên, tài khoản và người phụ trách dự án trên web. | Có | `api/admin.py` |
| BR-07 | Mỗi dự án có một PM phụ trách. PM tạo dự án là người phụ trách. PM chỉ thấy và sửa dự án của mình, kể cả khi truy cập bằng đường dẫn trực tiếp. Dự án cũ chưa có người phụ trách thì chỉ Admin thấy. | Có | `api/auth.py` |
| BR-08 | Admin được chuyển dự án sang PM khác. PM cũ mất quyền ngay sau đó. | Có | `api/admin.py` |
| BR-09 | PM chỉ biết nhân viên đủ giờ hay không, không thấy tên dự án hoặc task do PM khác phụ trách. | Có | `services/employee_profiles.py` |

## 2.2 Dự án và task

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-10 | Ngày kết thúc không được trước ngày bắt đầu, áp dụng cho dự án và task. | Có | `schemas.py` |
| BR-11 | Trạng thái dự án suy ra từ task chưa lưu trữ: `Completed` khi mọi task đã hoàn thành, `In Progress` khi có task đang chạy hoặc đã xong, còn lại là `Planning`. | Có | `api/projects.py` |
| BR-12 | Tiến độ dự án bằng số task hoàn thành chia cho tổng số task chưa lưu trữ. | Có | `api/projects.py` |
| BR-13 | Task mới ở `Planning`, chuyển sang `In-Progress` khi giao đội và `Completed` khi hoàn thành. Không quay lại trạng thái trước. | Có | `services/task_service.py` |
| BR-14 | Yêu cầu kỹ năng chỉ sửa được khi task ở `Planning`. Số người chỉ sửa được trước khi giao đội. | Có | `services/task_service.py`, `api/tasks.py` |
| BR-15 | Sửa task hoặc yêu cầu kỹ năng khi còn `Planning` sẽ xóa các đề xuất đội đã lưu. | Có | `services/task_service.py` |
| BR-16 | Đổi lịch, số giờ của task đang chạy phải kiểm tra lại công suất của cả đội. | Có | `services/task_service.py` |
| BR-17 | Xóa dự án hoặc task là lưu trữ. Bản ghi rời danh sách hoạt động, lịch sử của nhân viên vẫn còn. Lưu trữ dự án sẽ lưu trữ các task chỉ thuộc dự án đó. | Có | `api/projects.py`, `services/task_service.py` |
| BR-18 | Task phải nằm trong thời gian của dự án. | Có | `services/task_service.py` |
| BR-19 | Task đã `Completed` không sửa được nữa. | Có | `api/tasks.py` |
| BR-20 | Nếu chi phí ước tính vượt ngân sách dự án, hệ thống cảnh báo PM nhưng vẫn cho giao đội. Số đem so gồm các task đã giao cộng task đang xét. Ngân sách 0 coi là chưa đặt. | Có | `api/tasks.py` |

## 2.3 Yêu cầu kỹ năng và AI

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-21 | Mỗi yêu cầu có mức từ 1 đến 5 và độ ưu tiên từ 0 đến 3. Một task không có hai yêu cầu trùng tên kỹ năng. Tên không phân biệt chữ hoa, chữ thường và dùng lại kỹ năng đã có. | Có | `schemas.py`, `services/task_service.py` |
| BR-22 | Kỹ năng do Gemini gợi ý phải có trong [từ điển kỹ năng](../../data/reference/skill_ontology.csv). Tên ngoài từ điển và tên trùng bị bỏ. | Có | `services/skill_analysis.py` |
| BR-23 | Gợi ý chỉ được lưu sau khi PM xem, chỉnh và xác nhận. | Có | `api/tasks.py` |
| BR-24 | Khi Gemini lỗi hoặc chưa cấu hình, PM vẫn thêm được kỹ năng bằng tay. | Có | `services/skill_analysis.py` |

## 2.4 Công suất và phân công

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-25 | Số giờ của task là tổng cho cả đội, chia đều cho số người và số ngày làm việc từ thứ Hai đến thứ Sáu. Task chỉ rơi vào cuối tuần thì chia theo ngày lịch. Chưa tính ngày lễ. | Có | `services/capacity.py` |
| BR-26 | Công suất mỗi ngày bằng số giờ mỗi tuần (mặc định 40) chia 5, nhân với tỷ lệ `available` (mặc định 100%). | Có | `services/capacity.py` |
| BR-27 | Một người chỉ được nhận task nếu ở ngày bận nhất, tổng giờ của các task đang chạy cộng task mới không vượt công suất ngày. | Có | `services/capacity.py` |
| BR-28 | Ứng viên phải đang hoạt động, đủ công suất và có ít nhất một kỹ năng liên quan, trực tiếp hoặc tương đương. Mức của kỹ năng tương đương được nhân với hệ số tương đương. | Có | `services/team_optimizer.py` |
| BR-29 | Yêu cầu có độ ưu tiên 0 không tính vào điểm khớp. | Có | `services/team_optimizer.py` |
| BR-30 | Hệ thống đề xuất tối đa ba đội đúng số người: **Best Coverage** (khớp cao nhất), **Cost Effective** (rẻ nhất, khớp ít nhất 60%), **Balanced** (60% kỹ năng, 40% chi phí). | Có | `services/team_optimizer.py` |
| BR-31 | Chi phí ước tính của task bằng tổng đơn giá mỗi giờ của đội nhân với số giờ mỗi người. | Có | `services/team_optimizer.py` |
| BR-32 | Khi giao đội, hệ thống khóa task và nhân viên, đọc lại lịch rồi mới ghi. Đội phải đúng số người, đủ công suất và mỗi người có kỹ năng liên quan. | Có | `services/task_service.py` |
| BR-33 | Khi task đang chạy, PM được thay một thành viên bằng một người khác. Người mới phải có ít nhất một kỹ năng liên quan và đủ công suất trong các ngày còn lại. | Có | `services/task_service.py` |
| BR-34 | Người bị thay được trả lại giờ từ ngày rời đội và vẫn giữ task trong lịch sử. Chỉ người còn trong đội lúc hoàn thành mới được cộng điểm. | Có | `services/task_service.py` |

Ví dụ BR-25 đến BR-27: task 80 giờ, 2 người, 10 ngày làm việc, mỗi người 4 giờ mỗi ngày. An làm 40 giờ mỗi tuần nên có 8 giờ mỗi ngày. Nếu An đang có task khác chiếm 5 giờ mỗi ngày trong khoảng đó, tổng là 9 giờ và An không nhận được.

## 2.5 Điểm kỹ năng và chứng chỉ

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-35 | Hoàn thành task cộng điểm theo độ khó (Easy 0,05, Medium 0,10, Hard 0,20) nhân với độ ưu tiên (mức 2 nhân 1,25, mức 3 nhân 1,5, còn lại nhân 1). | Có | `services/task_service.py` |
| BR-36 | Chỉ kỹ năng được yêu cầu mà nhân viên đã có mới được cộng. Kỹ năng tương đương không được cộng. | Có | `services/task_service.py` |
| BR-37 | Điểm kỹ năng tối đa là 5. Biến động và thông báo dùng số điểm thực cộng. | Có | `services/skill_scores.py` |
| BR-38 | Hoàn thành hoặc duyệt lại cùng một mục không cộng điểm lần hai. | Có | `services/task_service.py`, `api/certificates.py` |
| BR-39 | Minh chứng chứng chỉ là tệp PDF, tối đa 5 MiB. | Có | `api/certificates.py` |
| BR-40 | PM duyệt hoặc từ chối một lần. Khi duyệt, PM chọn kỹ năng và cộng 0 đến 5 điểm. Đã quyết định thì không đổi được. | Có | `api/certificates.py` |
| BR-41 | Mỗi quyết định tạo một thông báo cho nhân viên. Màn hình hiển thị 50 thông báo mới nhất. Mở danh sách sẽ đánh dấu đã đọc mọi thông báo, kể cả tin cũ hơn. Thông báo đã đọc vẫn được giữ. | Có | `api/certificates.py` |
| BR-42 | Duyệt với 0 điểm chỉ ghi nhận chứng chỉ, không thêm kỹ năng mới ở mức 0. | Có | `api/certificates.py` |

Ví dụ BR-35 và BR-37: task Hard yêu cầu Python ưu tiên 3 cộng 0,20 × 1,5 = 0,30. Người đang có 4,9 chỉ tăng 0,1 và dừng ở 5.

## 2.6 Nhân viên và lộ trình học

| Mã | Quy tắc | Trạng thái | Nguồn |
| --- | --- | --- | --- |
| BR-43 | Hồ sơ nhân viên bắt buộc có mã, tên, email và đơn giá mỗi giờ. Email không trùng nhau. | Có | `schemas.py`, `tools/database_admin.py` |
| BR-44 | Nhập CSV lại sẽ cập nhật hồ sơ, giữ nguyên chứng chỉ và điểm kỹ năng đã có. Tệp nhân viên trống hoặc có một lỗi thì không lưu dòng nào, kể cả điểm kỹ năng. | Có | `tools/database_admin.py` |
| BR-45 | Nhân viên nghỉ việc được chuyển sang ngừng hoạt động, không bị xóa. Tài khoản bị khóa và không còn trong danh sách ứng viên. Mở lại hoạt động không tự mở khóa tài khoản. | Có | `api/admin.py` |
| BR-46 | Nhân viên còn task đang chạy phải được thay trong đội trước khi ngừng hoạt động. | Có | `api/admin.py` |
| BR-47 | Lộ trình học lấy kỹ năng thiếu theo thứ tự: task đang làm, task đang đề xuất nhân viên vào đội, nhu cầu chung của các task còn mở (tối đa 3). Kỹ năng trùng giữ ở nhóm đứng trước. | Có | `services/employee_profiles.py` |
| BR-48 | Mỗi kỹ năng thiếu có tối đa 3 mentor đang hoạt động, đạt mức yêu cầu, và các khóa học từ [danh mục](../../data/reference/courses.json). | Có | `services/employee_profiles.py`, `services/course_catalog.py` |
| BR-49 | Nhóm nhu cầu chung chỉ gợi ý kỹ năng mà nhân viên hoặc đồng nghiệp cùng vị trí đã có. | Có | `services/employee_profiles.py` |

[← Tổng quan](01_tong_quan.md) · [Mục lục](README.md) · [Yêu cầu chức năng →](03_yeu_cau_chuc_nang.md)
