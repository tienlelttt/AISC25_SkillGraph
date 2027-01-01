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

## 4.2 Hoạt động và tuần tự

Trong sơ đồ hoạt động, mỗi làn là một bên tham gia, hộp vuông ở làn Neo4j là nút hoặc quan hệ được đọc, ghi. Trong sơ đồ tuần tự, tên đối tượng là tên trang, tên tệp trong `skillgraph` hoặc tên nút, quan hệ trong Neo4j.

**Nhóm Tài khoản:** [UC01](#uc01-đăng-nhập-đăng-xuất), [UC02](#uc02-tra-cứu-tài-khoản), [UC03](#uc03-quản-lý-tài-khoản)

**Nhóm Dự án:** [UC04](#uc04-tra-cứu-dự-án), [UC05](#uc05-quản-lý-dự-án), [UC06](#uc06-chuyển-pm-phụ-trách), [UC07](#uc07-quản-lý-task), [UC08](#uc08-hoàn-thành-task)

**Nhóm Kỹ năng và AI:** [UC09](#uc09-xác-định-kỹ-năng-cho-task), [UC10](#uc10-gợi-ý-kỹ-năng-bằng-ai)

**Nhóm Phân công:** [UC11](#uc11-tìm-và-giao-đội), [UC12](#uc12-đổi-thành-viên)

**Nhóm Nhân viên:** [UC13](#uc13-tra-cứu-nhân-viên), [UC14](#uc14-quản-lý-hồ-sơ-nhân-viên), [UC15](#uc15-nhập-nhân-viên-từ-csv), [UC16](#uc16-ngừng-hoặc-mở-lại-hoạt-động), [UC17](#uc17-xem-hồ-sơ-năng-lực), [UC18](#uc18-xem-thông-báo), [UC19](#uc19-gửi-chứng-chỉ), [UC20](#uc20-duyệt-chứng-chỉ)

**Nhóm Lộ trình học:** [UC21](#uc21-xem-lộ-trình-học), [UC22](#uc22-xem-và-liên-hệ-mentor), [UC23](#uc23-xem-khóa-học-đề-xuất)

**Nhóm Dữ liệu:** [UC24](#uc24-vận-hành-dữ-liệu)

### UC01 Đăng nhập, đăng xuất

![Hoạt động UC01 Đăng nhập, đăng xuất](../hinh/brd/03_hd_uc01.png)

![Tuần tự UC01 Đăng nhập, đăng xuất](../hinh/brd/04_sd_uc01.png)

### UC02 Tra cứu tài khoản

![Hoạt động UC02 Tra cứu tài khoản](../hinh/brd/03_hd_uc02.png)

![Tuần tự UC02 Tra cứu tài khoản](../hinh/brd/04_sd_uc02.png)

### UC03 Quản lý tài khoản

![Hoạt động UC03 Quản lý tài khoản](../hinh/brd/03_hd_uc03.png)

![Tuần tự UC03 Quản lý tài khoản](../hinh/brd/04_sd_uc03.png)

### UC04 Tra cứu dự án

![Hoạt động UC04 Tra cứu dự án](../hinh/brd/03_hd_uc04.png)

![Tuần tự UC04 Tra cứu dự án](../hinh/brd/04_sd_uc04.png)

### UC05 Quản lý dự án

![Hoạt động UC05 Quản lý dự án](../hinh/brd/03_hd_uc05.png)

![Tuần tự UC05 Quản lý dự án](../hinh/brd/04_sd_uc05.png)

### UC06 Chuyển PM phụ trách

![Hoạt động UC06 Chuyển PM phụ trách](../hinh/brd/03_hd_uc06.png)

![Tuần tự UC06 Chuyển PM phụ trách](../hinh/brd/04_sd_uc06.png)

### UC07 Quản lý task

![Hoạt động UC07 Quản lý task](../hinh/brd/03_hd_uc07.png)

![Tuần tự UC07 Quản lý task](../hinh/brd/04_sd_uc07.png)

### UC08 Hoàn thành task

![Hoạt động UC08 Hoàn thành task](../hinh/brd/03_hd_uc08.png)

![Tuần tự UC08 Hoàn thành task](../hinh/brd/04_sd_uc08.png)

### UC09 Xác định kỹ năng cho task

![Hoạt động UC09 Xác định kỹ năng cho task](../hinh/brd/03_hd_uc09.png)

![Tuần tự UC09 Xác định kỹ năng cho task](../hinh/brd/04_sd_uc09.png)

### UC10 Gợi ý kỹ năng bằng AI

![Hoạt động UC10 Gợi ý kỹ năng bằng AI](../hinh/brd/03_hd_uc10.png)

![Tuần tự UC10 Gợi ý kỹ năng bằng AI](../hinh/brd/04_sd_uc10.png)

### UC11 Tìm và giao đội

![Hoạt động UC11 Tìm và giao đội](../hinh/brd/03_hd_uc11.png)

![Tuần tự UC11 Tìm và giao đội](../hinh/brd/04_sd_uc11.png)

### UC12 Đổi thành viên

![Hoạt động UC12 Đổi thành viên](../hinh/brd/03_hd_uc12.png)

![Tuần tự UC12 Đổi thành viên](../hinh/brd/04_sd_uc12.png)

### UC13 Tra cứu nhân viên

![Hoạt động UC13 Tra cứu nhân viên](../hinh/brd/03_hd_uc13.png)

![Tuần tự UC13 Tra cứu nhân viên](../hinh/brd/04_sd_uc13.png)

### UC14 Quản lý hồ sơ nhân viên

![Hoạt động UC14 Quản lý hồ sơ nhân viên](../hinh/brd/03_hd_uc14.png)

![Tuần tự UC14 Quản lý hồ sơ nhân viên](../hinh/brd/04_sd_uc14.png)

### UC15 Nhập nhân viên từ CSV

![Hoạt động UC15 Nhập nhân viên từ CSV](../hinh/brd/03_hd_uc15.png)

![Tuần tự UC15 Nhập nhân viên từ CSV](../hinh/brd/04_sd_uc15.png)

### UC16 Ngừng hoặc mở lại hoạt động

![Hoạt động UC16 Ngừng hoặc mở lại hoạt động](../hinh/brd/03_hd_uc16.png)

![Tuần tự UC16 Ngừng hoặc mở lại hoạt động](../hinh/brd/04_sd_uc16.png)

### UC17 Xem hồ sơ năng lực

![Hoạt động UC17 Xem hồ sơ năng lực](../hinh/brd/03_hd_uc17.png)

![Tuần tự UC17 Xem hồ sơ năng lực](../hinh/brd/04_sd_uc17.png)

### UC18 Xem thông báo

![Hoạt động UC18 Xem thông báo](../hinh/brd/03_hd_uc18.png)

![Tuần tự UC18 Xem thông báo](../hinh/brd/04_sd_uc18.png)

### UC19 Gửi chứng chỉ

![Hoạt động UC19 Gửi chứng chỉ](../hinh/brd/03_hd_uc19.png)

![Tuần tự UC19 Gửi chứng chỉ](../hinh/brd/04_sd_uc19.png)

### UC20 Duyệt chứng chỉ

![Hoạt động UC20 Duyệt chứng chỉ](../hinh/brd/03_hd_uc20.png)

![Tuần tự UC20 Duyệt chứng chỉ](../hinh/brd/04_sd_uc20.png)

### UC21 Xem lộ trình học

![Hoạt động UC21 Xem lộ trình học](../hinh/brd/03_hd_uc21.png)

![Tuần tự UC21 Xem lộ trình học](../hinh/brd/04_sd_uc21.png)

### UC22 Xem và liên hệ mentor

![Hoạt động UC22 Xem và liên hệ mentor](../hinh/brd/03_hd_uc22.png)

![Tuần tự UC22 Xem và liên hệ mentor](../hinh/brd/04_sd_uc22.png)

### UC23 Xem khóa học đề xuất

![Hoạt động UC23 Xem khóa học đề xuất](../hinh/brd/03_hd_uc23.png)

![Tuần tự UC23 Xem khóa học đề xuất](../hinh/brd/04_sd_uc23.png)

### UC24 Vận hành dữ liệu

![Hoạt động UC24 Vận hành dữ liệu](../hinh/brd/03_hd_uc24.png)

![Tuần tự UC24 Vận hành dữ liệu](../hinh/brd/04_sd_uc24.png)

## 4.3 Lớp nghiệp vụ

Sơ đồ lớp mô tả khái niệm nghiệp vụ. Mã nguồn không có lớp tương ứng, dữ liệu nằm trực tiếp trong Neo4j. `Assignment`, `PersonSkill` và `TaskRequirement` là quan hệ `WORK_ON`, `HAS_SKILL` và `REQUIRES`. Khi một người rời đội, `WORK_ON` được thay bằng `LEFT_TASK`.

![Lớp nghiệp vụ](../hinh/brd/06_lop_nghiep_vu.png)

## 4.4 Trạng thái

### Task

![Trạng thái task](../hinh/brd/07_tt_task.png)

"Đã lưu trữ" không phải giá trị của `status`. Hệ thống ghi thời điểm vào `archivedAt` và giữ nguyên `status` cũ. Dữ liệu cũ có thể dùng `Pending` thay cho `Planning` và `In Progress` thay cho `In-Progress`, mã đọc được cả hai.

### Yêu cầu chứng chỉ

![Trạng thái yêu cầu chứng chỉ](../hinh/brd/07_tt_chung_chi.png)

[← Yêu cầu chức năng](03_yeu_cau_chuc_nang.md) · [Mục lục](README.md) · [Yêu cầu phi chức năng →](05_yeu_cau_phi_chuc_nang.md)
