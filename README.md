# thai-son-b-app-api

## Prompt 10 - Background Task

Project này đã tích hợp background task để gửi email khi task được assign.

### Tính năng
- Gửi email bất đồng bộ bằng FastAPI BackgroundTasks
- Tách logic email ra service riêng: [app/services/email_service.py](app/services/email_service.py)
- Request không bị chặn, API vẫn trả về nhanh

### Cách hoạt động
- Khi task được update và có assignee mới, hệ thống sẽ queue một email notification.
- Email được xử lý phía sau sau khi response đã được trả về.

### Biến môi trường SMTP
Nếu bạn muốn gửi email thật, cấu hình:

```bash
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=support.vase@gmail.com
SMTP_PASSWORD=szypcfovkfjtzdpg
SMTP_FROM_EMAIL=support.vase@gmail.com
SMTP_USE_TLS=true
```

Nếu chưa cấu hình SMTP, hệ thống sẽ log nội dung email thay vì làm request lỗi.
