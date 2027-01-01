# 4. Sơ đồ

[← Mục lục](README.md)

Sơ đồ kiến trúc nằm ở [Tổng quan](01_tong_quan.md#15-kiến-trúc), sơ đồ đồ thị nằm ở [Mô hình dữ liệu](06_mo_hinh_du_lieu.md).

## 4.1 Use case

Sơ đồ tổng quát có đủ 24 use case. Mỗi nhóm có một sơ đồ chi tiết, trong đó các thao tác như thêm, sửa, khóa là phần mở rộng của use case chính.

### Tổng quát

![Use case tổng quát](../hinh/brd/02_uc_tong_quat.png)

### Use case nhóm Tài khoản

![Use case nhóm Tài khoản](../hinh/brd/02_uc_tai_khoan.png)

### Use case nhóm Dự án

![Use case nhóm Dự án](../hinh/brd/02_uc_du_an.png)

### Use case nhóm Kỹ năng và AI

![Use case nhóm Kỹ năng và AI](../hinh/brd/02_uc_ky_nang_ai.png)

### Use case nhóm Phân công

![Use case nhóm Phân công](../hinh/brd/02_uc_phan_cong.png)

### Use case nhóm Nhân viên

![Use case nhóm Nhân viên](../hinh/brd/02_uc_nhan_vien.png)

### Use case nhóm Lộ trình học

![Use case nhóm Lộ trình học](../hinh/brd/02_uc_lo_trinh.png)

### Use case nhóm Dữ liệu

![Use case nhóm Dữ liệu](../hinh/brd/02_uc_du_lieu.png)

## 4.2 Hoạt động

### UC06 Hoàn thành task

![Hoạt động hoàn thành task](../hinh/brd/03_hd_uc06.png)

### UC07 Xác định kỹ năng cho task

![Hoạt động xác định kỹ năng](../hinh/brd/03_hd_uc07.png)

### UC08 Tìm và giao đội

![Hoạt động tìm và giao đội](../hinh/brd/03_hd_uc08.png)

### UC09 Đổi thành viên

![Hoạt động đổi thành viên](../hinh/brd/03_hd_uc09.png)

### UC10 Quản lý nhân viên

![Hoạt động quản lý nhân viên](../hinh/brd/03_hd_uc10.png)

### UC13 và UC14 Gửi và duyệt chứng chỉ

![Hoạt động gửi và duyệt chứng chỉ](../hinh/brd/03_hd_uc13_uc14.png)

### UC15 Xem lộ trình học

![Hoạt động xem lộ trình học](../hinh/brd/03_hd_uc15.png)

## 4.3 Tuần tự

Tên đối tượng là tên tệp trong `skillgraph/api` và `skillgraph/services`, hoặc tên nút trong Neo4j.

### UC01 Đăng nhập

![Tuần tự đăng nhập](../hinh/brd/04_sd_uc01.png)

### UC07 Xác định kỹ năng bằng AI

![Tuần tự xác định kỹ năng bằng AI](../hinh/brd/04_sd_uc07.png)

### UC08 Tìm và giao đội

![Tuần tự tìm và giao đội](../hinh/brd/04_sd_uc08.png)

### UC14 Duyệt chứng chỉ

![Tuần tự duyệt chứng chỉ](../hinh/brd/04_sd_uc14.png)

## 4.4 Lớp nghiệp vụ

Sơ đồ lớp mô tả khái niệm nghiệp vụ. Mã nguồn không có lớp tương ứng, dữ liệu nằm trực tiếp trong Neo4j. `Assignment`, `PersonSkill` và `TaskRequirement` là quan hệ `WORK_ON`, `HAS_SKILL` và `REQUIRES`. Khi một người rời đội, `WORK_ON` được thay bằng `LEFT_TASK`.

![Lớp nghiệp vụ](../hinh/brd/06_lop_nghiep_vu.png)

## 4.5 Trạng thái

### Task

![Trạng thái task](../hinh/brd/07_tt_task.png)

"Đã lưu trữ" không phải giá trị của `status`. Hệ thống ghi thời điểm vào `archivedAt` và giữ nguyên `status` cũ. Dữ liệu cũ có thể dùng `Pending` thay cho `Planning` và `In Progress` thay cho `In-Progress`, mã đọc được cả hai.

### Yêu cầu chứng chỉ

![Trạng thái yêu cầu chứng chỉ](../hinh/brd/07_tt_chung_chi.png)

[← Yêu cầu chức năng](03_yeu_cau_chuc_nang.md) · [Mục lục](README.md) · [Yêu cầu phi chức năng →](05_yeu_cau_phi_chuc_nang.md)
