# 7. Điểm còn mở

[← Mục lục](README.md)

## 7.1 Đã chốt

- Có vai trò Admin trên web. Nhập CSV chỉ là cách nhập hàng loạt.
- PM chỉ thấy và quản lý dự án của mình.
- PM tự thêm dự án mình phụ trách. Liên kết hệ thống nội bộ là hướng mở rộng.
- Được đổi thành viên khi task đang chạy, có kiểm tra lại công suất.

## 7.2 Chốt ngày 27/12/2026

| Số | Vấn đề | Quyết định |
| --- | --- | --- |
| 1 | Chi phí vượt ngân sách (BR-20) | Cảnh báo, vẫn cho giao. So ngân sách với tổng chi phí ước tính của các task đã giao cộng task đang xét. Ngân sách 0 coi là chưa đặt |
| 2 | Task ngoài thời gian dự án (BR-18) | Không cho phép |
| 3 | Sửa task đã hoàn thành (BR-19) | Không cho phép |
| 4 | Duyệt chứng chỉ 0 điểm (BR-42) | Chỉ ghi nhận chứng chỉ, không thêm kỹ năng |
| 5 | Lộ trình học xét vị trí nhân viên (BR-49) | Có, ở nhóm nhu cầu chung |
| 6 | Nhân viên nghỉ khi còn task đang chạy (BR-46) | PM đổi thành viên trước, sau đó Admin mới ngừng hoạt động |
| 7 | Người duyệt chứng chỉ (BR-40) | PM nào cũng duyệt được |
| 8 | Dự án có sẵn chưa có người phụ trách (BR-07) | Admin gán PM. Trước đó chỉ Admin thấy |

## 7.3 Chốt ngày 30/12/2026

| Số | Vấn đề | Quyết định |
| --- | --- | --- |
| 1 | Nhập CSV với tệp nhân viên trống (BR-44) | Báo lỗi, không lưu điểm kỹ năng của tệp còn lại |
| 2 | Người có hơn 50 thông báo chưa đọc (BR-41) | Mở danh sách là đánh dấu đã đọc tất cả, vẫn hiển thị 50 tin mới nhất |
| 3 | Khóa học nội bộ chưa có trang riêng (BR-48) | Nút ghi rõ **Open public resource** vì liên kết mở tài liệu công khai |

## 7.4 Hạn chế chưa có kế hoạch

- Không sửa được thông tin dự án sau khi tạo. Khách hàng, mô tả và ngân sách được lưu nhưng không hiển thị lại.
- Không khôi phục được dự án và task đã lưu trữ.
- Người dùng không tự đổi mật khẩu, không có chức năng quên mật khẩu. Admin đặt lại mật khẩu.
- Không sửa được tên, email, vai trò của tài khoản Admin và PM, không xóa được tài khoản. Email của Employee đổi theo hồ sơ.
- Nhân viên không nhận thông báo khi được giao task và không xem lại được các yêu cầu chứng chỉ đã gửi.
- Chưa có hệ thống học nội bộ. Cả 85 khóa ở mục **LMS courses** mở tài liệu công khai. Trong 145 khóa bên ngoài, 2 khóa mở thẳng trang khóa học, 143 khóa mở trang tìm kiếm hoặc danh mục.
- Nút liên hệ mentor chỉ mở ứng dụng email. Hệ thống không gửi thư và không lưu lần liên hệ.
- Chỉ lưu lần chuyển PM gần nhất, không lưu lịch sử các PM trước.
- Admin chưa sửa được điểm kỹ năng trên web, chỉ nhập điểm ban đầu bằng tệp CSV.
- Chi phí ước tính không tách phần của người đã rời đội, nên chỉ dùng để cảnh báo.
- Công suất chưa tính ngày lễ và ngày nghỉ phép.
- Khi gợi ý mentor, hệ thống không xét người đó còn thời gian hay không.

[← Mô hình dữ liệu](06_mo_hinh_du_lieu.md) · [Mục lục](README.md)
