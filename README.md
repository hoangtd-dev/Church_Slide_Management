# Slide thờ phượng

Web app tạo file `.pptx` thờ phượng hằng tuần từ file PowerPoint mẫu. Không dùng AI.
Đặc tả ban đầu: [PROMPT_Church_Slide_App.md](PROMPT_Church_Slide_App.md) (xem mục
[Khác biệt so với đặc tả](#khác-biệt-so-với-đặc-tả)).

Repository gồm hai phần deploy riêng:

| Thư mục | Là gì | Tài liệu |
|---|---|---|
| [server/](server/) | API (FastAPI), giữ dữ liệu và dựng file slide | [server/README.md](server/README.md) |
| [web/](web/) | Giao diện (React) | [web/README.md](web/README.md) |

```
trình duyệt ──> web (file tĩnh React, nginx)
     └────────> server (FastAPI) ──> server/data (JSON + .pptx)
                                └─> vietchristian.com
```

Trên Vercel, server lưu dữ liệu trong Vercel Blob thay cho `server/data`.

Hai phần không dùng chung mã nguồn hay file cấu hình. Trình duyệt tải trang từ web rồi gọi
thẳng tới server.

## Chạy trên máy

Cần Docker Desktop. Không cần cơ sở dữ liệu.

```bash
cp server/.env.example server/.env    # rồi điền APP_USERNAME và APP_PASSWORD
mkdir -p server/data
docker compose up -d --build          # http://localhost:5173
```

Lần đầu sử dụng: đặt file mẫu (xem [Template](server/README.md#template)), nhập lời ở
**Thư viện bài hát**, rồi vào **Tạo slide tuần này**.

Bản chạy trên máy chỉ mở cho chính máy đó: trang web ở `http://localhost:5173` (hoặc
`http://127.0.0.1:5173`), server ở cổng 8000. Muốn dùng từ máy khác hay đưa lên mạng thì làm
theo phần *Deploy* của từng thư mục.

Chế độ phát triển (tự nạp lại): chạy [server](server/README.md#chạy-riêng-để-phát-triển) và
[web](web/README.md#chạy-riêng-để-phát-triển) mỗi bên một cửa sổ. Không chạy cùng lúc với bản
Docker: hai tiến trình cùng ghi một file bài hát có thể làm mất thay đổi.

**Sao lưu:** chép cả thư mục `server/data/`. Thư mục này và `server/.env` không đưa vào git.

## Khác biệt so với đặc tả

- HTML gốc của vietchristian đánh số câu bằng `<a class="VersePrintClass">`, không phải
  `<sup>`; parser nhận cả hai.
- Bộ tra tải trọn chương nên không dùng `<meta name="description">` để kiểm chứng chéo; thay
  vào đó đối chiếu `<h1>` với sách và chương yêu cầu.
- Slide mẫu Bài giảng chỉ cần in nghiêng ở câu hoặc ở ô địa chỉ; app áp dụng cho cả hai.
- Theo yêu cầu sau đặc tả (thay các quy tắc vị trí và đánh số ở mục 7, 8):
  - Phần 2 chọn được nhiều đoạn Kinh Thánh, slide theo thứ tự người dùng xếp.
  - Slide đối đáp không ghi số câu (kể cả số gõ ở đầu dòng khi dán). Slide Bài giảng
    vẫn ghi số câu.
  - Câu đối đáp xen kẽ chữ thẳng và chữ nghiêng, bắt đầu bằng chữ thẳng, liên tục qua các
    đoạn. Phần 3 giữ kiểu chữ của slide mẫu.
  - Chữ trên các slide được canh giữa theo cả hai chiều (slide tiêu đề dời cả đường kẻ). Câu
    bài giảng quá cao thì dịch lên vừa đủ để không chạm ô địa chỉ. Bìa giữ như mẫu.
- Theo yêu cầu sau đặc tả: người dùng duyệt lời bài hát ở trang **Bài hát**. Bài mới và bài
  vừa đổi lời ở trạng thái chờ duyệt; vẫn tạo được slide, kèm cảnh báo.
- Theo yêu cầu sau đặc tả: bỏ Supabase (lưu bằng file, đăng nhập bằng tài khoản trong
  cấu hình của server); bỏ trang Lịch sử, Cấu hình và Kinh Thánh; không cache và không tải sẵn Kinh Thánh;
  chỉ có một template; không lưu file đã tạo; không còn đối chiếu với các tuần đã làm tay
  (spec mục 13).
- Khi vietchristian.com không truy cập được, chỉ Phần 2 còn cách dán tay; Phần 3 phải chờ.
- API chạy một worker để giới hạn tốc độ gọi vietchristian.com có hiệu lực.
- Gộp slide chỉ áp dụng cho lời bài hát trong cùng một khổ / điệp khúc.
