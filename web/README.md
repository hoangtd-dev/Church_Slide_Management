# Web

React + Vite + Tailwind. Chỉ là giao diện: mọi dữ liệu đi qua [server](../server/README.md).
Chạy cùng server trên máy: xem [README chung](../README.md).

## Chạy riêng để phát triển

Cần Node 20.19+ và server đang chạy ở cổng 8000.

```bash
npm install && npm run dev      # http://localhost:5173
npm test && npm run build
```

## Deploy

Trình duyệt gọi thẳng server. Đặt địa chỉ server **trước khi build** (xem
[.env.example](.env.example)); đổi địa chỉ thì phải build lại.

- Vercel: tạo project thứ hai từ cùng repository, *Root Directory* là `web`, thêm biến
  `VITE_API_URL` rồi deploy. [vercel.json](vercel.json) lo việc trả `index.html` cho trang con.
- Hosting tĩnh khác: đặt biến `VITE_API_URL=https://api.example.com`, lệnh `npm run build`, thư mục
  xuất `dist/`, và trả `index.html` cho mọi đường dẫn không khớp file.
- Docker: `docker build --build-arg VITE_API_URL=https://api.example.com -t church-slide-web .`
  Cổng lắng nghe đổi bằng biến `PORT` (mặc định 80).

Build trên Vercel mà thiếu `VITE_API_URL` (hoặc thiếu `https://`) sẽ dừng với thông báo lỗi.
Nơi khác thì trang web báo chưa có địa chỉ server khi mở.

Ở server cần `ALLOWED_HOSTS=api.example.com` và `ALLOWED_ORIGINS=https://slide.example.com`.

### Chọn tên miền

- **Nên dùng chung tên miền gốc** (`slide.example.com` và `api.example.com`): đăng nhập chạy
  trên mọi trình duyệt với cấu hình mặc định.
- **Khác tên miền gốc** (kể cả hai địa chỉ `*.vercel.app`, vốn được tính là hai site): server cần
  `COOKIE_SAMESITE=none`, nhưng cookie đăng nhập thành cookie bên thứ ba nên Safari (cả trên
  iPhone) và một số trình duyệt chặn, không đăng nhập được.

## Cấu trúc

| Thư mục | Nội dung |
|---|---|
| `src/features` | Mỗi trang một thư mục |
| `src/components` | Thành phần dùng chung, `ui/` là bộ giao diện cơ bản |
| `src/lib` | Gọi API, kiểu dữ liệu, tiện ích |

`src/lib/types.ts` phản chiếu các model của server; đổi API thì sửa cả hai.
