# 5. Yêu cầu phi chức năng

[← Mục lục](README.md)

## 5.1 Danh sách yêu cầu

| Mã | Nhóm | Yêu cầu | Trạng thái |
| --- | --- | --- | --- |
| NFR-01 | Bảo mật | Cookie phiên có `HttpOnly` và `SameSite=Strict`. Bật `Secure` bằng `SESSION_COOKIE_SECURE=true` khi chạy HTTPS. | Có |
| NFR-02 | Bảo mật | Cơ sở dữ liệu chỉ lưu mã băm SHA-256 của khóa phiên và mã băm Argon2 của mật khẩu. | Có |
| NFR-03 | Bảo mật | Yêu cầu ghi dữ liệu từ nguồn khác bị từ chối (403). | Có |
| NFR-04 | Bảo mật | Quyền được kiểm tra ở API, không chỉ ẩn nút trên giao diện. | Có |
| NFR-05 | Bảo mật | Khóa Gemini chỉ nằm ở máy chủ. Gemini chỉ nhận tên task, mô tả PM nhập và danh sách kỹ năng, không nhận hồ sơ nhân viên. | Có |
| NFR-06 | Toàn vẹn | Giao đội, hoàn thành task và duyệt chứng chỉ dùng giao dịch có khóa, nên thao tác đồng thời không làm vượt công suất hoặc cộng điểm hai lần. | Có |
| NFR-07 | Độ tin cậy | Gemini có thời gian chờ 20 giây. Gemini lỗi không ảnh hưởng chức năng khác. | Có |
| NFR-08 | Hiệu năng | Mỗi lần giải của bộ tối ưu có giới hạn 10 giây. | Có |
| NFR-09 | Vận hành | `/health` trả 503 khi Neo4j không khả dụng. Dữ liệu nằm trong volume Docker, có script sao lưu kèm mã kiểm tra SHA-256. | Có |
| NFR-10 | Tương thích | Giao diện dùng được ở bề rộng 375, 768, 1024 và 1440 px. | Có |
| NFR-11 | Tiếp cận | Dùng được bằng bàn phím, có chỉ báo tiêu điểm và tôn trọng tùy chọn giảm chuyển động của hệ điều hành. | Có |
| NFR-12 | Truy vết | Lưu người duyệt và thời điểm duyệt chứng chỉ. | Có |
| NFR-13 | Truy vết | Lưu người và thời điểm khi Admin chuyển dự án, khóa tài khoản hoặc PM đổi thành viên. | Có |
| NFR-14 | Bảo mật | Giới hạn số lần đăng nhập sai theo BR-04. Bộ đếm nằm trong bộ nhớ, nên mất khi khởi động lại và chỉ đúng khi chạy một tiến trình. | Có |

## 5.2 Giao diện

- Bốn màn hình đăng nhập, Admin, PM và Employee dùng chung bảng màu với nền `#F6F9FF`, chữ `#15233F` và nút chính `#2456E6`, định nghĩa trong [theme.css](../../static/common/theme.css). Nút, icon, biểu mẫu, hộp thoại và thông báo dùng chung [ui.css](../../static/common/ui.css) và [ui.js](../../static/common/ui.js).
- Khi mất mạng, hết giờ chờ, lỗi máy chủ hoặc dữ liệu đã bị người khác thay đổi, trang nêu lý do, giữ nội dung đang nhập và cho thử lại. Hết phiên hoặc mất kết nối cơ sở dữ liệu khi mở trang thì chuyển về trang đăng nhập kèm lý do.
- Khi máy chủ có bản mới, trang đang mở hiện thông báo để người dùng tự tải lại.
- Màn hình PM có điều hướng cạnh danh sách dự án. Ở bề rộng từ 900 px trở xuống, điều hướng của PM và Admin ẩn sau nút **Menu**, bảng công việc cuộn trong vùng riêng, hai cột của trợ lý AI xếp dọc.
- Màn hình Employee có hai tab là **Project history** và **My learning path**. Phím mũi tên chuyển tab. Phím Escape đóng hộp thoại và đưa tiêu điểm về nút đã mở.
- Màn hình Admin dùng lại thành phần của màn hình PM, có ba mục **Projects**, **Employees** và **Accounts**. Mục **Projects** ghi PM phụ trách và nhân viên của từng dự án.

### Công cụ UI/UX

Bố cục dựa trên gợi ý từ UI/UX Pro Max. Chạy lệnh sau từ thư mục dự án để tra cứu. Xem thêm [hướng dẫn công cụ](../../.agents/skills/ui-ux-pro-max/SKILL.md) và [nguồn, phiên bản](../../.agents/skills/ui-ux-pro-max/UPSTREAM.md).

```powershell
python .\.agents\skills\ui-ux-pro-max\scripts\search.py "internal workforce dashboard accessible light" --design-system --density 7 -p SkillGraph
```

[← Sơ đồ](04_so_do.md) · [Mục lục](README.md) · [Mô hình dữ liệu →](06_mo_hinh_du_lieu.md)
