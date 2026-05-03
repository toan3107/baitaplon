# Face Access Control - BTL AI

Hệ thống nhận diện khuôn mặt phục vụ kiểm soát ra vào phòng lab/công ty. Dự án được đóng gói bằng Docker Compose, gồm frontend người dùng, frontend admin, backend API, worker nền, PostgreSQL, MinIO, Qdrant, Redis và nginx.

## Use case

Admin đăng ký người được phép ra vào, upload ảnh khuôn mặt mẫu. Worker nền sinh embedding từ ảnh và lưu vào Qdrant. Khi người dùng đứng trước camera, giao diện user gửi frame lên backend, backend tạo embedding, tìm vector gần nhất trong Qdrant và trả về kết quả `authorized` hoặc `unknown`. Mọi lần nhận diện được lưu log và snapshot.

## Kiến trúc

```text
Browser User UI  ----\
                      nginx ---- backend API ---- PostgreSQL
Browser Admin UI ----/              |      |------ MinIO
                                    |      |------ Qdrant
                                    |
                                  Redis queue ---- worker
```

Các thành phần:

- `frontend-user`: giao diện camera, upload ảnh test, hiển thị kết quả nhận diện.
- `frontend-admin`: đăng nhập admin, thêm người, upload ảnh mẫu, xem job, xem log, chỉnh threshold.
- `backend`: FastAPI xử lý auth, CRUD, upload ảnh, nhận diện, lưu log.
- `worker`: xử lý job nền sinh embedding từ ảnh mẫu.
- `postgres`: lưu admin, hồ sơ người dùng, ảnh, job, log, setting.
- `minio`: object storage lưu ảnh gốc và snapshot.
- `qdrant`: vector database lưu embedding khuôn mặt.
- `redis`: queue cho job nền.
- `nginx`: reverse proxy route web và API.

## Công nghệ

- Frontend: React + Vite
- Backend: FastAPI + SQLAlchemy
- Worker: Python worker dùng Redis queue
- Database: PostgreSQL
- Object storage: MinIO
- Vector database: Qdrant
- Queue: Redis
- Reverse proxy: nginx
- Container: Docker Compose

## AI pipeline

Luồng đăng ký:

```text
Admin upload ảnh -> MinIO -> tạo job Redis -> worker -> detect/crop face -> embedding -> Qdrant
```

Luồng nhận diện:

```text
Camera frame -> backend -> detect/crop face -> embedding -> Qdrant nearest search -> threshold -> log
```

Phiên bản này dùng engine embedding nhẹ chạy cục bộ bằng OpenCV + NumPy để demo end-to-end ổn định trong Docker. Có thể thay phần `backend/app/face_engine.py` bằng DeepFace/InsightFace nếu nhóm muốn độ chính xác cao hơn.

## Cách chạy

Yêu cầu:

- Docker
- Docker Compose

Chạy hệ thống:

```bash
cp .env.example .env
docker-compose up -d --build
```

Mở các trang:

- User UI: http://localhost:8080
- Admin UI: http://localhost:8080/admin/
- API docs: http://localhost:8000/docs
- MinIO console: http://localhost:9001
- Qdrant: http://localhost:6333/dashboard

Tài khoản admin mặc định:

```text
Email: admin@example.com
Password: admin123456
```

Đổi thông tin này trong `.env` trước khi nộp hoặc deploy.

## Luồng demo

1. Chạy `docker-compose up -d --build`.
2. Mở `http://localhost:8080/admin/`.
3. Đăng nhập bằng tài khoản admin.
4. Tạo một người dùng mới, ví dụ `SV001 - Nguyễn Văn A`.
5. Upload 3 đến 5 ảnh khuôn mặt mẫu.
6. Chờ job chuyển sang `done`, ảnh chuyển sang `indexed`.
7. Mở `http://localhost:8080`.
8. Bật camera hoặc upload ảnh để nhận diện.
9. Xem kết quả `authorized` hoặc `unknown`.
10. Quay lại admin để xem log nhận diện.

## API chính

- `POST /api/auth/login`
- `GET /api/admin/persons`
- `POST /api/admin/persons`
- `PUT /api/admin/persons/{person_id}`
- `DELETE /api/admin/persons/{person_id}`
- `POST /api/admin/persons/{person_id}/images`
- `GET /api/admin/jobs`
- `GET /api/admin/logs`
- `GET /api/admin/settings`
- `PUT /api/admin/settings/threshold`
- `POST /api/recognition/frame`
- `GET /api/health`

## Docker Hub

File `docker-compose.yml` đã có tag image theo namespace:

```text
${DOCKERHUB_NAMESPACE}/face-access-backend:latest
${DOCKERHUB_NAMESPACE}/face-access-frontend-user:latest
${DOCKERHUB_NAMESPACE}/face-access-frontend-admin:latest
```

Để build và push:

```bash
docker login
docker-compose build
docker-compose push backend frontend-user frontend-admin
```

Nếu tài khoản Docker Hub không phải `toan3107`, sửa `DOCKERHUB_NAMESPACE` trong `.env`.

## Biến môi trường

Xem đầy đủ trong `.env.example`.

Các biến quan trọng:

- `DATABASE_URL`
- `REDIS_URL`
- `QDRANT_URL`
- `MINIO_ENDPOINT`
- `MINIO_ACCESS_KEY`
- `MINIO_SECRET_KEY`
- `ADMIN_EMAIL`
- `ADMIN_PASSWORD`
- `JWT_SECRET`
- `FACE_MATCH_THRESHOLD`
- `DOCKERHUB_NAMESPACE`

## GitHub

Theo yêu cầu đề bài:

- Repo phải để `private`.
- Mời tất cả thành viên nhóm vào repo.
- Thêm quyền đọc cho các tài khoản giảng viên: `daovietanh190499`, `Toan-Nguyen26`, `anhsuplo-87`, `20020054-spm`, `hphungg`.
- Không commit `.env`, token, API key, mật khẩu thật hoặc file nhạy cảm.

## Cấu trúc thư mục

```text
face-access-control/
  backend/
  frontend-user/
  frontend-admin/
  nginx/
  docker-compose.yml
  .env.example
  README.md
```

## Hạn chế và hướng phát triển

- Engine embedding hiện tại tối ưu cho demo hệ thống, chưa mạnh như ArcFace/InsightFace.
- Nên bổ sung model InsightFace nếu cần accuracy cao hơn.
- Có thể thêm monitoring bằng Prometheus/Grafana.
- Có thể thêm CI/CD build và push Docker image tự động.
- Có thể deploy public bằng VPS, Cloudflare Tunnel hoặc Kubernetes/Helm.

