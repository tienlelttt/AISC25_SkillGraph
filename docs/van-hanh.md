# Vận hành và bảo trì SkillGraph

Xem [hướng dẫn chạy thử](../README.md#chạy-thử-trên-máy) để cài ứng dụng và nạp dữ liệu mẫu.

## Cấu hình ứng dụng

- Ứng dụng đọc biến môi trường theo thứ tự ưu tiên từ tiến trình, `.env.local` đến `.env`. Neo4j driver được dùng chung theo vòng đời ứng dụng. Đặt `SESSION_COOKIE_SECURE=true` khi triển khai qua HTTPS.
- Ứng dụng chạy ở `127.0.0.1:5000`. Đổi bằng biến `HOST` và `PORT`. Chỉ chạy một tiến trình, vì bộ đếm đăng nhập sai nằm trong bộ nhớ.
- Mật khẩu và khóa thật chỉ nằm trong `.env.local`. Nếu lỡ đưa lên GitHub, đổi hoặc hủy khóa đó ngay. Xóa tệp ở commit sau là chưa đủ vì giá trị vẫn còn trong lịch sử.
- Giao diện gọi API bằng đường dẫn tương đối, ví dụ `/api/v1/login`, để dùng cùng tên miền và cổng với ứng dụng.
- Đặt `GEMINI_API_KEY` để bật gợi ý kỹ năng. Có thể chọn mô hình bằng `GEMINI_MODEL`. [Google AI Studio](https://aistudio.google.com/app/apikey)
- Khi thêm kỹ năng chuẩn, cập nhật [từ điển kỹ năng](../data/reference/skill_ontology.csv) để ứng dụng đối chiếu kết quả từ Gemini.

## Quản trị Neo4j và tài khoản

- Mở [Neo4j Browser](http://localhost:17474/browser/) và kết nối tới `bolt://127.0.0.1:17687` bằng tài khoản `neo4j` và mật khẩu trong `.env.local`.
- Chạy `.\.venv\Scripts\python.exe manage_db.py seed` để nạp 9 tệp CSV trong [data/sample](../data/sample). Có thể chạy lại để bổ sung dữ liệu mẫu còn thiếu. Dùng `manage_db.py init` nếu chỉ cần tạo schema.
- Để nhập nhân viên thật, bỏ qua lệnh `seed` và chạy `.\.venv\Scripts\python.exe manage_db.py employees nhan-vien.csv --skills ky-nang.csv`. Hai tệp lưu dạng UTF-8, dùng cột như [people.csv](../data/sample/people.csv) và [rel_person_has_skill.csv](../data/sample/rel_person_has_skill.csv). Các cột `personId`, `personName`, `gmail` và `costPerHour` là bắt buộc. Tệp có lỗi thì không bản ghi nào được lưu.
- Chạy lại lệnh `employees` để cập nhật hồ sơ. Ô trống giữ nguyên giá trị cũ. Chứng chỉ và điểm kỹ năng đã có trong hệ thống được giữ nguyên. Lệnh báo các kỹ năng mới nằm ngoài từ điển để kiểm tra chính tả.
- Tạo tài khoản Admin đầu tiên bằng `manage_db.py account --email <email> --admin`. Sau đó Admin quản lý nhân viên, tài khoản và người phụ trách dự án trên web.
- Dự án có từ trước chưa có người phụ trách nên PM không thấy. Admin gán từng dự án trên web, hoặc chạy `manage_db.py projects --manager <email PM>` để gán tất cả cho một PM.
- Đăng nhập sai 5 lần với cùng email và địa chỉ IP sẽ bị chặn đến hết 15 phút kể từ lần sai đầu. Khởi động lại ứng dụng sẽ xóa bộ đếm này.
- Để tạo tài khoản Employee, thêm `--person-id` vào lệnh `manage_db.py account` và dùng email trùng với hồ sơ nhân viên.

## Theo dõi và duy trì dữ liệu

- Dùng `docker compose --env-file .env.local ps` để xem trạng thái container. Endpoint [health](http://127.0.0.1:5000/health) truy vấn Neo4j và trả HTTP 503 khi cơ sở dữ liệu không khả dụng.
- Dữ liệu Neo4j nằm trong volume `skillgraph-aisc25_data`. Tùy chọn Compose `restart: unless-stopped` cho phép khởi động lại dịch vụ khi Docker chạy lại, trừ khi container đã được dừng thủ công. Khởi động dịch vụ bằng `docker compose --env-file .env.local up -d --wait`. Tùy chọn `docker compose down -v` xóa cả volume dữ liệu. [Docker volumes](https://docs.docker.com/engine/storage/volumes/), [Docker restart policies](https://docs.docker.com/engine/containers/start-containers-automatically/)

## Xử lý lỗi thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| `docker compose` báo không kết nối được Docker | Mở Docker Desktop, đợi đến khi báo đang chạy rồi chạy lại lệnh |
| `Set NEO4J_PASSWORD in .env.local` | Điền `NEO4J_PASSWORD` trong `.env.local` và thêm `--env-file .env.local` vào lệnh |
| Đăng nhập báo `Database is temporarily unavailable` | Chạy `docker compose --env-file .env.local up -d --wait`, rồi mở lại trang |
| Cổng 17474 hoặc 17687 đang được dùng | Đặt `SKILLGRAPH_HTTP_PORT` và `SKILLGRAPH_BOLT_PORT` trong `.env.local`, rồi sửa cổng trong `NEO4J_URI` cho khớp cổng Bolt |
| Cổng 5000 đang được dùng | Đặt `PORT` trong `.env.local`, ví dụ `PORT=5050` |
| Đổi `NEO4J_PASSWORD` xong thì không kết nối được | Mật khẩu chỉ được đặt khi tạo volume. Điền lại mật khẩu cũ, hoặc đổi trong Neo4j bằng `ALTER CURRENT USER SET PASSWORD` trước |
| PM đăng nhập nhưng không thấy dự án | Dự án chưa có người phụ trách. Admin gán trên web hoặc chạy `manage_db.py projects --manager <email PM>` |
| Quên mật khẩu | Admin đặt lại trên web. Nếu là Admin, chạy lại lệnh `manage_db.py account --email <email> --admin` |

## Sao lưu và phục hồi

1. Sau thay đổi dữ liệu quan trọng hoặc trước khi nâng cấp, chạy `.\scripts\backup_db.ps1` từ thư mục dự án. Script tạm dừng Neo4j, ghi `neo4j.dump` và tệp kiểm tra SHA-256 vào `SkillGraphBackups` bên cạnh thư mục dự án, rồi khởi động lại dịch vụ. Giữ thêm một bản ở vị trí riêng có kiểm soát truy cập. [Neo4j offline dump](https://neo4j.com/docs/operations-manual/current/backup-restore/offline-backup/)
2. Đối chiếu SHA-256 trước khi phục hồi. Dùng volume mới, gắn thư mục chứa dump vào `/backups` và nạp bằng `neo4j-admin database load neo4j --from-path=/backups`. Cấu hình tài khoản quản trị và mật khẩu Bolt cho container mới. Khởi động thử và đối chiếu dữ liệu trước khi chuyển ứng dụng sang volume đã phục hồi. [Neo4j Docker dump and load](https://neo4j.com/docs/operations-manual/current/docker/dump-load/)

Khi dùng AuraDB Free để demo qua Internet, kiểm tra chính sách tạm dừng và xóa instance. Nếu instance còn ở trạng thái Paused, có thể thử Resume và tải snapshot. Nếu instance đã bị xóa, dùng dump đã lưu hoặc dữ liệu gốc để dựng lại. [Chính sách AuraDB Free](https://support.neo4j.com/s/article/17480821630355--Aura-Instance-Access-Issues-Understanding-Pausing-Resuming-and-Auto-Delete-Policy)
