# Cloudflare R2 Setup Guide

## 🔧 Bước 1: Tạo Cloudflare R2 Account

1. Đăng ký/đăng nhập vào [Cloudflare Dashboard](https://dash.cloudflare.com/)
2. Vào **R2 Object Storage** từ sidebar
3. Chọn **Create bucket**
4. Đặt tên bucket (ví dụ: `myapp-avatars`)
5. Chọn region gần nhất với users

## 🔑 Bước 2: Tạo API Token

1. Vào **Manage R2 API tokens**
2. Chọn **Create API token**
3. **Permissions**: 
   - `Object:Edit` cho bucket của bạn
   - `Object:Read` cho bucket của bạn
4. Copy **Access Key ID** và **Secret Access Key**

## 🌐 Bước 3: Setup Public Access (Tùy chọn)

1. Vào bucket settings
2. **Public access**: Enable
3. Copy **Public bucket URL** (https://your-bucket.your-account.r2.dev)
4. Hoặc setup **Custom domain** nếu muốn

## ⚙️ Bước 4: Cấu Hình Application

1. Copy `.env.example` thành `.env`:
```bash
cp .env.example .env
```

2. Cập nhật `.env`:
```env
# Enable cloud storage
STORAGE_TYPE=cloudflare

# R2 Configuration
R2_ACCOUNT_ID=your-account-id-here
R2_ACCESS_KEY_ID=your-access-key-here
R2_SECRET_ACCESS_KEY=your-secret-key-here
R2_BUCKET_NAME=myapp-avatars
R2_PUBLIC_URL=https://myapp-avatars.your-account.r2.dev
```

## 🚀 Bước 5: Test Upload

1. Start server:
```bash
uvicorn app.main:app --reload
```

2. Test upload avatar qua Swagger UI:
   - Vào http://localhost:8000/docs
   - Login để lấy token
   - Upload avatar qua `/users/me/avatar`
   - Kiểm tra response có URL dạng: `https://your-bucket.your-account.r2.dev/avatars/user_1_abc123.jpg`

## 📊 Kiểm Tra Usage

1. Vào Cloudflare Dashboard > R2
2. Xem **Storage usage** và **Request metrics**
3. Free tier: 10GB storage + unlimited bandwidth

## 🔄 Chuyển Đổi Storage Type

Để chuyển từ local sang cloud hoặc ngược lại:

1. Thay đổi `STORAGE_TYPE` trong `.env`
2. Restart server
3. Files mới sẽ lưu theo type mới
4. Files cũ vẫn hoạt động bình thường

## ⚠️ Lưu Ý

- **Backup keys**: Lưu API keys an toàn
- **CORS**: Setup nếu cần access từ browser
- **CDN**: R2 tự động có global CDN
- **Cost**: Monitor usage để tránh phí phát sinh
