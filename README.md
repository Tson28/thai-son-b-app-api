# thai-son-b-app-api

## task 13 - Docker

Project chạy bằng Docker Compose với 3 service:
- FastAPI API
- PostgreSQL
- Redis

### Các file Docker
- Dockerfile: build image cho FastAPI
- docker-compose.yml: khởi động toàn bộ hệ thống

### Chạy hệ thống
```bash
docker compose up --build
```

### Các endpoint và service
- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Giải thích từng file
- Dockerfile: dùng Python 3.12 slim, cài requirements, chạy uvicorn.
- docker-compose.yml: định nghĩa service api, db, redis; expose cổng và mount volume.
