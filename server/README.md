# Server (API)

FastAPI, Python 3.12. Giữ bài hát và template, tra Kinh Thánh, dựng file `.pptx`.
Chạy cùng trang web trên máy: xem [README chung](../README.md).

## Chạy riêng để phát triển

```bash
cp .env.example .env            # rồi điền APP_USERNAME và APP_PASSWORD
python3.12 -m venv .venv && ./.venv/bin/pip install -r requirements-dev.txt
./.venv/bin/uvicorn app.main:create_app --factory --reload      # cổng 8000
```

Chưa cài LibreOffice và poppler thì file vẫn tạo được, chỉ không có ảnh kiểm tra. Trình duyệt
headless dự phòng khi vietchristian.com chặn truy cập là tùy chọn:
`pip install playwright && playwright install chromium`.

Kiểm tra: `./.venv/bin/pytest && ./.venv/bin/ruff check .` (một số test pptx chạy thêm trên
`data/template/template.pptx` nếu file này có mặt).

## Deploy

Hai cách, khác nhau ở nơi lưu bài hát và template. Cả hai đều cần các biến môi trường sau:

| Biến | Ý nghĩa |
|---|---|
| `APP_USERNAME`, `APP_PASSWORD` | Bắt buộc. Dùng mật khẩu dài, ngẫu nhiên |
| `ALLOWED_HOSTS` | Tên miền của server, ví dụ `api.example.com`. Trên Vercel không cần đặt, trừ khi server không nhận ra tên miền của mình |
| `ALLOWED_ORIGINS` | Bắt buộc. Địa chỉ trang web, ví dụ `https://slide.example.com` |
| `COOKIE_SAMESITE` | `lax` (mặc định) hoặc `none`, xem [web/README.md](../web/README.md) |
| `SESSION_DAYS`, `SONGS_MAX_COUNT`, `SONGS_MAX_MB`, `BIBLE_MIN_INTERVAL` | Xem [.env.example](.env.example) |

Kiểm tra sống: `GET /health`; trường `storage` là `blob` hoặc `disk` (trên Vercel phải là
`blob`). Yêu cầu này cũng bị xét `Host`, nên nếu nền tảng gọi bằng tên
khác thì thêm tên đó vào `ALLOWED_HOSTS`.

### Vercel

1. Tạo project từ repository, đặt *Root Directory* là `server`. Vercel dùng `index.py` làm điểm
   vào và cài thư viện từ `requirements.txt`. Đừng thêm `pyproject.toml` không khai báo thư
   viện: Vercel sẽ ưu tiên nó và không cài gì.
2. Vào tab **Storage**, tạo một **Blob** store loại **Private** rồi kết nối với project này.
   Vercel tự thêm biến để server dùng Blob (`BLOB_STORE_ID` hoặc `BLOB_READ_WRITE_TOKEN`).
3. Thêm các biến môi trường ở bảng trên, rồi **Redeploy** (biến chỉ có hiệu lực ở lần deploy
   sau). Tên miền `*.vercel.app` của project được nhận tự động, nhờ tùy chọn *Automatically
   expose System Environment Variables* (mặc định đang bật).
4. Mở trang web, tải template và nhập bài hát.

Khác với bản chạy trên máy:

- Không có LibreOffice nên **không có ảnh kiểm tra**; file `.pptx` vẫn tạo bình thường.
- Mỗi request và response tối đa **4,5 MB**, nên file mẫu phải nhỏ hơn mức đó. File slide trả
  về được mã hóa nên to thêm một phần ba: giữ file mẫu dưới khoảng 3 MB là an toàn.
- Có thể có nhiều instance chạy song song: hai người cùng sửa thư viện đúng một lúc thì lần lưu
  sau ghi đè lần trước. Giới hạn đăng nhập sai và tốc độ tra Kinh Thánh tính riêng từng
  instance.
- Gói miễn phí giới hạn số lần đọc ghi Blob mỗi tháng; xem
  [mức hiện hành](https://vercel.com/docs/vercel-blob/usage-and-pricing).

### Máy chủ có ổ đĩa (Docker)

Build image từ thư mục này (`docker build -t church-slide-server .`). Cần:

1. **Ổ đĩa bền** gắn vào `/srv/data`, ghi được bởi uid 1000. Không có thì mỗi lần deploy là mất
   bài hát và template.
2. **Một instance, một worker**: dữ liệu là file và giới hạn tốc độ tra Kinh Thánh nằm trong
   bộ nhớ.
3. **HTTPS** ở phía trước (mật khẩu đi trong yêu cầu đăng nhập).

Cổng lắng nghe đổi bằng biến `PORT` (mặc định 8000). Chuyển dữ liệu từ máy lên: chép
`data/songs.json` và `data/template/template.pptx` vào ổ đĩa của server. Không cần chép
`session.key`.

### Đăng nhập

Một tài khoản dùng chung. Để trống thì không ai vào được. Đổi tên hoặc mật khẩu rồi khởi động
lại là mọi phiên cũ hết hiệu lực. Nhập sai 5 lần trong một phút thì đăng nhập bị khóa tạm 60
giây (khóa chung, không theo địa chỉ IP). Phiên nằm trong cookie HttpOnly, ký bằng khóa
`session.key` lưu cùng dữ liệu; xóa file này (rồi khởi động lại) cũng đăng xuất tất cả.

## Template

App dùng đúng một file mẫu. Có hai cách đặt, cách nào cũng thay file cũ:

- tải lên ở trang **Template**; hoặc
- chép vào `server/data/template/template.pptx` (đúng tên này). App nhận ra file đã đổi và phân tích
  lại, không cần khởi động lại.

File mới được đoán vai trò slide tự động; kiểm tra và chỉnh ở trang **Template**. App đoán theo
chữ trên slide (`Song 1`, `KINH THÁNH ĐỐI ĐÁP`, `BÀI GIẢNG`), slide đứng sau chúng, và khung địa
chỉ viền ở nửa dưới slide Bài giảng. Slide bìa là slide đầu tiên. Vị trí và cỡ chữ của slide lời
và slide Kinh Thánh không lấy từ file mẫu mà theo
[app/domain/layout.py](app/domain/layout.py): mẫu dùng khổ slide hay bố cục khác thì
phải sửa các số ở đó.

## Dữ liệu được lưu

Trên ổ đĩa là thư mục dưới đây; trên Vercel là các file cùng tên trong Blob store.

```
server/data/                   # đổi bằng DATA_DIR; không đưa vào git
├── songs.json                 # thư viện bài hát
├── songs.json.bak             # bản ngay trước lần ghi gần nhất
├── session.key                # khóa ký phiên đăng nhập, tự sinh
└── template/
    ├── template.pptx          # file mẫu (một bản duy nhất)
    └── template.json          # kết quả phân tích, tự sinh
```

**Sao lưu:** chép cả thư mục dữ liệu sang nơi khác. `songs.json.bak` chỉ cứu được đúng một lần
ghi, không thay cho sao lưu.

Không lưu: file slide đã tạo (trả thẳng về trình duyệt), Kinh Thánh (tra trực tiếp từ
vietchristian.com, chỉ giữ trong bộ nhớ 15 phút), lịch sử. Lựa chọn đang làm dở ở trang tạo
slide nằm trong trình duyệt.

### Định dạng `songs.json`

```json
{
  "version": 1,
  "songs": [
    {
      "id": "…",
      "title": "Tên bài",
      "author": null,
      "raw_lyrics": "1. Dòng một…",
      "manual_sections": null,
      "created_at": "2026-11-29T00:00:00Z",
      "approved_at": null
    }
  ]
}
```

`approved_at` là lúc người dùng duyệt phần lời đang lưu; `null` nghĩa là chờ duyệt. Đổi lời
thì giá trị này bị xóa.

`manual_sections` khác `null` nghĩa là lời đã sửa tay và khóa ghi đè. Lời đã làm sạch không
được lưu mà tính lại khi đọc. File hỏng thì app báo lỗi và **không ghi đè**.

### Khi nào cần cơ sở dữ liệu

App cảnh báo ở đầu mọi trang khi thư viện đạt **80%** của 1.000 bài hoặc 2 MB, và đổi sang
cảnh báo đỏ khi vượt. App không chặn việc lưu. Đo trên máy phát triển (mỗi bài khoảng 950 ký
tự), thời gian chủ yếu là phân tích lời khi tải danh sách:

| Số bài | Kích thước file | Phân tích lời cả danh sách | Dữ liệu danh sách gửi về |
|---:|---:|---:|---:|
| 50 | 0,08 MB | 0,02 giây | 0,15 MB |
| 1.000 | 1,6 MB | 0,4 giây | 3 MB |
| 2.000 | 3,1 MB | 1,3 giây | 6 MB |
| 5.000 | 7,9 MB | 2,5 giây | 15 MB |

Đổi ngưỡng bằng `SONGS_MAX_COUNT`, `SONGS_MAX_MB` (xem [.env.example](.env.example)).

**Chuyển sang cơ sở dữ liệu:** viết một lớp thỏa `SongRepository` trong
[app/infra/ports.py](app/infra/ports.py), thay `JsonSongRepository` ở
[app/container.py](app/container.py), và chép các bài từ `songs.json` sang. Router,
giao diện và quy tắc xử lý lời không phải đổi; phần cảnh báo sức chứa khi đó có thể bỏ.

## Cấu trúc

Luồng dựng slide:

```
ServiceConfig → resolver (lời + câu Kinh Thánh) → composer → SlideSpec[]
                                                    ├─> xem trước (web)
                                                    └─> builder .pptx → validator → verifier → render
```

| Thư mục | Trách nhiệm | Được phụ thuộc vào |
|---|---|---|
| `app/domain` | Quy tắc thuần: làm sạch lời, chia slide, địa chỉ, hình học, sức chứa | chỉ chính nó |
| `app/pptx` | Phân tích, dựng và kiểm tra file OOXML | domain |
| `app/infra` | Lưu file (đĩa, Vercel Blob), vietchristian, LibreOffice (theo `ports.py`) | domain |
| `app/services` | Use case, điều phối | domain, pptx, giao diện ở `ports.py` |
| `app/api` | Router HTTP, đăng nhập, chặn yêu cầu từ nguồn lạ | services |

[app/container.py](app/container.py) là nơi duy nhất ráp hạ tầng vào service.

Danh sách 66 sách và bí danh nằm ở `app/domain/bible/books.py`; trang web đọc qua API.
Các thông số hình học, cỡ chữ nằm ở `app/domain/layout.py`.

## Giới hạn của ước lượng dòng

Số dòng được ước lượng bằng DejaVu Sans Bold × 0,9 (spec mục 5.2). Ảnh render dùng font dự
phòng rộng hơn font thật, nên câu dài có thể trông chạm ô tham chiếu trong ảnh. Hãy xem lại
các slide đó trong PowerPoint.
