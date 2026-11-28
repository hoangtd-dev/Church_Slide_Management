# PROMPT CHO CLAUDE CODE — Web app tạo slide thờ phượng tiếng Việt (React + Supabase, không dùng AI)

Bạn là kỹ sư phần mềm senior. Hãy xây một **web app** để người phụ trách slide của hội thánh tạo file `.pptx` thờ phượng hằng tuần **chỉ bằng thao tác chọn + bấm "Generate slide"**. App lấy **file PowerPoint mẫu** làm template (giữ nguyên master, layout, ảnh nền, font, màu), chỉ thay chữ và thêm/bớt slide.

**Ràng buộc kiến trúc (bắt buộc):**
- **Không gọi AI/LLM ở bất kỳ đâu trong app** (không Claude/OpenAI API, không "AI sửa lời", không "AI tra Kinh Thánh"). Mọi logic là thuật toán xác định (deterministic) như mô tả bên dưới.
- **Frontend: React** (Vite + TypeScript, gợi ý TanStack Query, React Router, Tailwind/shadcn; giao diện tiếng Việt, UTF-8).
- **Database: Supabase** (Postgres + Storage; Auth tùy chọn, mặc định 1 tài khoản email/password cho cả hội thánh; bật RLS).
- **Backend: tự chọn.** Khuyến nghị **Python FastAPI** (dựng pptx bằng `lxml` + `zipfile`, đo chữ bằng `Pillow`, tra web bằng `httpx`, truy cập Supabase bằng `supabase-py`/service key), chạy local hoặc Docker. Lý do: thao tác XML pptx và LibreOffice (render kiểm tra) tiện nhất trong Python; Supabase Edge Functions không phù hợp để dựng pptx/chạy LibreOffice. Frontend gọi backend qua REST; frontend đọc/ghi dữ liệu đơn giản (thư viện bài hát…) có thể gọi thẳng Supabase bằng supabase-js (qua RLS), còn mọi thứ nặng (tra Kinh Thánh, chia slide, dựng pptx) qua backend. Service key chỉ nằm ở backend, **không bao giờ** lộ ra frontend.
- Tuyệt đối **không dùng python-pptx để gán text** (mất định dạng). Dựng pptx bằng cách nhân bản XML slide mẫu (mục 3).

Tài liệu mô tả **toàn bộ** hành vi, kể cả quy tắc nhỏ, hằng số hình học, thuật toán, tra Kinh Thánh, tình huống mơ hồ, lỗi đã gặp. **Đừng bỏ sót chi tiết nào. Đừng tự thiết kế lại giao diện slide.**

---------------------------------------------------------------------

## 0. Bối cảnh

- Người dùng: người phụ trách slide Hội Thánh Mùa Gặt (Sydney). Mỗi tuần cần: 5–6 bài hát (kèm lời), một đoạn "Kinh Thánh đối đáp", và vài đoạn "Câu gốc / Bài giảng".
- Có sẵn **file .pptx mẫu** (vd `Thờ phượng Chúa_1.11.2026.pptx`, 67 slide) — nguồn sự thật duy nhất về giao diện.
- Kết quả: `Thờ Phượng_<ngày.tháng.năm>.pptx` mở được bằng PowerPoint, không lỗi XML, không chữ tràn viền, đúng nội dung đã chọn.

---------------------------------------------------------------------

## 1. QUY TRÌNH NGƯỜI DÙNG MONG MUỐN (luồng chính)

Một màn hình "Tạo slide tuần này" (wizard 1 trang, có thể cuộn, các khối đánh số 1→5), cuối cùng là nút **Generate slide**:

1. **Chọn template**: dropdown các template đã tải lên (mặc định template gần nhất). Có nút "Tải template mới" (upload .pptx → lưu Storage → phân tích → xem ánh xạ vai trò slide, mục 3.0).
2. **Thông tin buổi**: ngày (date picker, mặc định Chúa nhật gần nhất, hiển thị `d.m.yyyy`), tên file tự sinh `Thờ Phượng_<d.m.yyyy>.pptx` (sửa được), tùy chọn "ghi tên/ngày lên slide bìa" (tắt mặc định → giữ nguyên bìa mẫu).
3. **Phần 1 – Bài hát**: chọn **5–6 bài từ Thư viện bài hát** (mục 1.2), sắp thứ tự bằng kéo-thả. Mỗi bài chọn: tiêu đề slide ngăn cách = "Song N" (mặc định) hoặc tên bài; tùy chọn "(x2) nhân đôi"; nút xem trước các slide lời của bài đó. Nếu bài chưa có lời → cảnh báo, chặn Generate (hoặc cho tạo chỉ slide tiêu đề nếu người dùng tick "bỏ qua lời").
4. **Phần 2 – Kinh Thánh đối đáp**: chọn **một** nguồn: (a) **Chọn từ Kinh Thánh**: sách → chương → câu từ–đến (cả chương nếu để trống), hoặc (b) **Dán văn bản** (mỗi câu một dòng, có thể không có số; chọn cách đánh số: số thật/1..N). Hiện danh sách câu với checkbox để bỏ bớt câu; xem trước.
5. **Phần 3 – Câu gốc / Bài giảng**: danh sách các **đoạn Kinh Thánh**, mỗi đoạn là một dòng có: sách (dropdown 66 sách, cho gõ tìm không dấu), chương, **câu từ → câu đến** (chọn khoảng cụ thể), nút "Tải câu". Sau khi tải, hiện **danh sách từng câu có checkbox** để người dùng **chọn/bỏ từng câu hoặc kéo chọn khoảng** (vd chỉ lấy câu 3–5 trong chương). Nhãn ô tham chiếu **tự sinh từ khoảng câu thực sự chọn** (vd `Gia-cơ 5:7`, `1 Giăng 5:1-18`), cho phép sửa tay. Thêm/xóa/sắp xếp lại các đoạn (kéo-thả). Có ô **"nhập nhanh"** gõ kiểu `Cvu 6:4; Khai huyen 12:11; II sử ký 20` → bộ nhận dạng (mục 6.4) điền sẵn vào các dòng, người dùng kiểm tra rồi bấm tải.
6. Bên phải (hoặc dưới) là **Tóm tắt**: số bài, số slide dự kiến từng phần, cảnh báo (bài thiếu lời, câu sẽ hạ cỡ chữ, địa chỉ chưa tải được).
7. Nút **Generate slide** → backend dựng .pptx (không AI) → hiện **báo cáo giao** (mục 11) + lưới thumbnail xem trước + nút **Tải .pptx**. Đồng thời **lưu buổi này vào lịch sử** (mục 1.3) để mở lại/nhân bản cho tuần sau.

### 1.2 Thư viện bài hát (nơi nhập bài hát)
Trang "Thư viện bài hát":
- Danh sách có tìm kiếm (không dấu), lọc, sắp xếp theo lần dùng gần nhất / số lần dùng / tên.
- **Thêm/sửa bài**: ô *Tên bài*, ô *Tác giả/ghi chú (tùy chọn)*, ô lớn *Lời bài hát (dán nguyên bản, có thể kèm hợp âm/nhãn)*. Bên cạnh là **xem trước ngay (live)**: lời đã làm sạch (mục 4) + các slide đã chia (mục 5) + cảnh báo nghi lỗi chính tả. Có nút "Nhập hàng loạt" (dán nhiều bài, phân tách bằng dòng `=== Tên bài ===`).
- Lưu **cả bản gốc (raw)** và **bản đã phân tích (JSON các section)**; sửa raw thì phân tích lại. Cho phép sửa tay bản đã làm sạch (khóa ghi đè `manual_override`).
- **App KHÔNG tự tìm/cào/sinh lời bài hát** (bản quyền, và không dùng AI). Người dùng tự dán.
- Đếm lần dùng, `last_used_at` cập nhật mỗi khi Generate.

### 1.3 Lịch sử buổi thờ phượng
Bảng các buổi đã tạo: ngày, template, danh sách bài, đoạn Phần 2/3, file đã xuất (lưu Storage), báo cáo. Nút "Nhân bản làm buổi mới" và "Tải lại file".

### 1.4 Thư viện Kinh Thánh nội bộ (cache) 
Trang "Kinh Thánh": chọn sách/chương xem nội dung đã cache; nút **"Tải sẵn cả Kinh Thánh"** (job nền, 1189 chương, giới hạn 1–2 request/giây, có tiến độ, chạy lại được) để về sau tra offline; nút "Tải lại chương này"; cho **dán tay** một chương (đánh dấu `source='manual'`).

---------------------------------------------------------------------

## 1A. Thiết kế dữ liệu Supabase (Postgres) — tạo file migration SQL

```sql
-- Template
create table templates (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  storage_path text not null,            -- bucket 'templates'
  role_map jsonb not null,               -- {"cover":1,"song_title":2,"song_lyrics":3,"dd_title":30,"dd_verse":31,"sermon_title":54,"sermon_verse":55}
  analysis jsonb,                        -- shape/hình học đọc được từ mẫu
  is_default boolean default false,
  created_at timestamptz default now()
);
-- Thư viện bài hát
create table songs (
  id uuid primary key default gen_random_uuid(),
  title text not null,
  title_search text generated always as (lower(unaccent(title))) stored, -- bật extension unaccent
  author text,
  raw_lyrics text not null,
  parsed jsonb,                          -- [{type:"V"|"DK"|"BR", lines:[...]}]
  manual_override boolean default false,
  warnings jsonb,                        -- nghi lỗi chính tả/định dạng
  use_count int default 0,
  last_used_at timestamptz,
  created_at timestamptz default now(), updated_at timestamptz default now()
);
-- Cache Kinh Thánh
create table bible_verses (
  version text not null default 'btt',
  book_idx smallint not null,            -- 0..65
  chapter smallint not null,
  verse smallint not null,
  text text not null,
  source text not null default 'vietchristian', -- 'vietchristian' | 'manual'
  fetched_at timestamptz default now(),
  primary key (version, book_idx, chapter, verse)
);
create table bible_books (idx smallint primary key, name text not null, aliases text[] not null, chapters smallint not null);
-- Buổi thờ phượng (lịch sử)
create table services (
  id uuid primary key default gen_random_uuid(),
  service_date date not null,
  template_id uuid references templates(id),
  options jsonb not null,                -- {cover_text:bool, title_mode:"song_n"|"name", ...}
  songs jsonb not null,                  -- [{song_id, order, title_mode, repeat_x2}]
  part2 jsonb not null,                  -- {mode:"bible"|"paste", book_idx, chapter, verses:[..], pasted:"...", numbering:"real"|"seq"}
  part3 jsonb not null,                  -- [{book_idx, chapter, v_from, v_to, selected_verses:[..], label}]
  report jsonb, output_path text,        -- bucket 'outputs'
  created_at timestamptz default now()
);
```
- Storage buckets: `templates`, `outputs` (private; app dùng signed URL).
- RLS: chỉ user đã đăng nhập đọc/ghi; `bible_verses`/`bible_books` đọc công khai trong app. Seed `bible_books` (66 sách + alias, mục 6.3/6.4).
- Lưu cấu hình (hệ số đo chữ 0.9, +2pt/ký tự, các hằng số hình học) trong bảng `settings(key, value jsonb)` để chỉnh được mà không sửa code.

## 1B. API backend (REST, JSON)
- `POST /templates/analyze` (upload hoặc `template_id`) → liệt kê slide, đoán vai trò, trả hình học shape.
- `POST /songs/parse` {raw} → {parsed, warnings, slides_preview} (dùng cho live preview).
- `GET /bible/books`, `GET /bible/chapter?book=&chapter=` (cache-first, thiếu thì tra vietchristian rồi lưu), `POST /bible/prefetch` (job nền) + `GET /bible/prefetch/status`, `POST /bible/manual`.
- `POST /bible/parse-reference` {text} → danh sách {book_idx, chapter, v_from, v_to, confidence} (mục 6.4).
- `POST /services/preview` {config} → danh sách slide đã chia (model trung gian) + cảnh báo, **không** dựng file.
- `POST /services/generate` {config} → dựng pptx, validate, render kiểm tra (nếu có LibreOffice), lưu Storage, trả {download_url, report, thumbnails}.
- Mọi lỗi trả mã + thông điệp tiếng Việt; tác vụ dài (prefetch, render) chạy nền, frontend poll.

## 1C. Mô hình trung gian "SlideSpec" (tách logic khỏi việc dựng file)
Pipeline: `config → (parse bài hát, tra Kinh Thánh) → danh sách SlideSpec → (a) preview React vẽ bằng CSS từ chính hình học đã tính, (b) builder ghi pptx`. Mỗi SlideSpec: `{part, kind: cover|song_title|lyrics|dd_title|dd_verse|sermon_title|sermon_verse, template_slide, bg_image, overlay_alpha, paragraphs[{text, size, italic, color}], textbox{x,y,cx,cy}, ref_label?, ref_rect?, warnings[], shrunk:bool}`. Preview trong React dùng đúng số liệu này (không cần LibreOffice) và cho **chỉnh tay từng slide** (sửa chữ, đổi cỡ chữ, gộp/tách slide) → lưu vào `config.overrides`; builder tôn trọng overrides.

---------------------------------------------------------------------

## 2. Thông số giao diện lấy từ file mẫu (bắt buộc giữ nguyên)

- Khổ 16:9: **12192000 × 6858000 EMU**.
- Mọi slide nội dung gồm **3 lớp**: (1) ảnh nền full-slide (0,0 – 12192000×6858000); (2) hộp đen phủ toàn slide với độ trong suốt: **alpha ≈ 65% cho slide bài hát**, **≈ 50% cho slide Kinh Thánh/Bài giảng**; (3) textbox chữ ở trên cùng.
- **Không tự vẽ lại** ảnh nền hay hộp đen: luôn **sao chép nguyên khối XML** của slide mẫu rồi chỉ thay phần textbox chữ.
- Font: **"CMG Sans Medium"**, in đậm (`b="1"`), căn giữa, giãn chữ `spc="200"`, giãn dòng 150% (`<a:lnSpc><a:spcPct val="150000"/>`), màu trắng (`schemeClr bg1`). Tên font ghi trong file phải **giữ nguyên** dù máy không có font (không thay bằng font khác). Khi **render kiểm tra** thì dùng font dự phòng có hỗ trợ tiếng Việt.
- Ảnh nền: **slide 1 (bìa) dùng image1.jpg; Phần 1 (bài hát) dùng image2.jpg; Phần 2 và Phần 3 dùng image3.jpg** (đều nằm trong `ppt/media` của template). Layout dùng cho slide nội dung: "Title and Content" (slideLayout2); bìa dùng slideLayout1. Mỗi slide có đúng 2 relationship: layout và ảnh.
- **Slide tiêu đề ngăn cách**:
  - "Song N": chữ 44pt, màu `accent1` (xanh), nằm giữa slide (mẫu: textbox y≈1770469, cao 1003031, x=796753, cx=10598494). Có thể thay bằng tên bài hát nếu người dùng yêu cầu.
  - "KINH THÁNH ĐỐI ĐÁP": chữ trắng 44pt, **có 1 đường kẻ ngang trắng ngay dưới chữ** (giống slide 30 của mẫu) → luôn copy slide 30 nguyên bản.
  - "BÀI GIẢNG": cỡ **36pt**, trắng (giống slide 54 mẫu) → copy slide 54 nguyên bản.
- Slide bìa: **giữ nguyên slide 1 của mẫu**. Nếu người dùng cung cấp tên/ngày thì thêm textbox trùng font đè lên ảnh bìa; nếu không thì giữ nguyên.
- Chữ Kinh Thánh ở slide mẫu 31 và 55 **in nghiêng** (`i="1"`) cả câu lẫn ô tham chiếu; lời bài hát thì không nghiêng. Hãy đọc thuộc tính này từ slide mẫu và tái sử dụng (đừng hard-code, nhưng mặc định theo mẫu).

### Tên các shape trong slide mẫu
Textbox chứa chữ chính tên **"TextBox 5"** (id=6). Ở slide Phần 3 (mẫu 55) còn có: hình chữ nhật viền trắng không tô nền (ô tham chiếu, id=7) và **"TextBox 4"** (id=5) chứa địa chỉ, ví dụ "Giăng 1:12-13". Hộp đen phủ và ảnh nền là các shape riêng. Thuật toán thay nội dung: tìm `<p:sp>` có `name="TextBox 5"` và thay nguyên khối; với Phần 3 thay thêm `<a:t>` của ô tham chiếu.

---------------------------------------------------------------------

## 3. Cách dựng file .pptx (quy trình kỹ thuật đã chạy tốt)

1. **Giải nén** template ra thư mục làm việc (không sửa file gốc của người dùng; luôn làm trên bản sao).
2. Đọc các XML mẫu: `ppt/slides/slide1.xml` (bìa), `slide2.xml` (tiêu đề Song N), `slide3.xml` (lời bài hát), `slide30.xml`, `slide31.xml`, `slide54.xml`, `slide55.xml` (+ file `_rels` tương ứng; slide1 có `notesSlide`).
3. **Loại bỏ các `creationId`** trong `extLst` của mẫu khi nhân bản (regex `<a:extLst><a:ext uri="{FF2B5EF4-...}"><a16:creationId .../></a:ext></a:extLst>` và `<p:extLst><p:ext uri="{BB962C8B...}"><p14:creationId .../></p:ext></p:extLst>`) để tránh trùng GUID giữa các slide.
4. Sinh lần lượt các slide mới theo thứ tự: bìa → Phần 1 → Phần 2 → Phần 3. Mỗi slide mới = XML mẫu tương ứng với textbox được thay. Ghi `slideN.xml` + `slideN.xml.rels` (rId1 → `../slideLayouts/slideLayout{1|2}.xml`, rId2 → `../media/imageK.jpg`). Slide bìa copy nguyên cả rels (gồm notesSlide).
5. **Xóa toàn bộ slide cũ** của mẫu rồi ghi lại danh sách:
   - `ppt/presentation.xml`: thay `<p:sldIdLst>` bằng danh sách mới (id bắt đầu 256, r:id `rId100+i`). **Xóa phần `<p:extLst>` chứa `sectionLst`** nếu có (vì nó tham chiếu id slide cũ → PowerPoint báo lỗi). Không đổi thứ tự các phần tử con khác của `<p:presentation>`.
   - `ppt/_rels/presentation.xml.rels`: xóa mọi relationship `slides/slide*.xml` cũ, thêm relationship mới.
   - `[Content_Types].xml`: xóa các `Override` của `/ppt/slides/...`, thêm Override mới cho từng slide.
   - `docProps/app.xml`: cập nhật `<Slides>` = số slide mới; bỏ `HeadingPairs`/`TitlesOfParts` (tránh lệch số liệu).
6. **Dọn file mồ côi** (slide, media, rels không còn được tham chiếu) — dùng đúng bước "clean" sau khi `sldIdLst` đã chốt.
7. **Nén zip**: `[Content_Types].xml` phải là entry **đầu tiên**; không ghi entry thư mục (dùng `zip -X -D`); xóa file zip cũ trước khi nén lại.
8. Parse XML bằng `lxml`/`defusedxml` khi cần chỉnh cấu trúc; **không** round-trip qua `xml.etree` (làm hỏng namespace). Mọi text chèn vào phải **escape XML** (`&`, `<`, `>`).
9. Sau khi nén: chạy **validator OOXML** (nếu có script `validate.py --original <template>` thì dùng; nếu không thì ít nhất kiểm tra: mở bằng python-pptx chỉ để đọc, LibreOffice convert được, mọi relationship trỏ tới part tồn tại, content types đủ). Khi so với template phải **baseline theo template gốc** (template có thể tự có lỗi XSD).

### Cấu trúc 1 paragraph chữ (mẫu)
```xml
<a:p><a:pPr algn="ctr"><a:lnSpc><a:spcPct val="150000"/></a:lnSpc></a:pPr>
 <a:r><a:rPr lang="vi-VN" sz="4400" b="1" [i="1"] spc="200" dirty="0">
   <a:solidFill><a:schemeClr val="bg1"/></a:solidFill>
   <a:latin typeface="CMG Sans Medium" pitchFamily="2" charset="77"/></a:rPr>
  <a:t>…văn bản (đã escape)…</a:t></a:r></a:p>
```
Textbox: `<p:sp>` với `<p:cNvSpPr txBox="1"/>`, `<a:bodyPr wrap="square" rtlCol="0"><a:spAutoFit/></a:bodyPr>`, `<a:noFill/>`, `xfrm` do thuật toán tính (mục 7, 8).

---------------------------------------------------------------------

## 4. PHẦN 1 — Bài hát: nhập liệu, làm sạch, quy tắc

### 4.1 Đầu vào
Người dùng dán lời từng bài vào **Thư viện bài hát** (mục 1.2) (5–6 bài), thường có kèm: nhãn đoạn, số thứ tự, hợp âm, ghi chú trình diễn. Ví dụ các định dạng đã gặp:
- Có hợp âm trong ngoặc vuông: `[G]Với tất cả vinh [D]quang`, `Hallelu[G]jah`, `Gô-gô-[Am]tha`, `Ha- [D]lê-lu- [G]gia!`.
- Nhãn: `Chorus:`, `Bridge:`, `Verse 1/2/3`, `Điệp khúc`, `ĐK :`, `Câu 1…Câu 5`, `Bài 1:`, `(tự bỏ hợp âm đi)`, `(Không lấy hợp âm)`.
- Số mở đầu khổ: `1.Xin dâng…`, `1. Nguyện chúc…`, `2. Ha-lê-lu-gia…`.
- Ghi chú cho ban nhạc: `Hold for 1 measure`, `(Rall) Ending`, `(x2)`, `(Hey!)`.
- Khoảng trắng bất thường: hai dấu cách, dấu cách trước dấu phẩy (`Giê-xu , quyền bính`), dấu chấm dính chữ (`.trong tâm con`).
- Lời dài liền nhau không có nhãn (người dùng chỉ ngắt đoạn bằng dòng trống).

**Chỉ nhận tên bài hát mà không có lời → KHÔNG tự tìm/viết lời.** Lời bài hát có bản quyền; ứng dụng phải báo "Cần dán lời bài hát" và dừng ở bài đó (có thể cho phép tạo slide tiêu đề "Song N" rỗng để thêm lời sau). **Tuyệt đối không tự động cào lời từ web hay sinh lời từ trí nhớ.**

### 4.2 Quy tắc làm sạch (theo đúng thứ tự)
1. Chuẩn hóa xuống dòng (`\r\n` → `\n`), cắt khoảng trắng đầu/cuối mỗi dòng.
2. **Bỏ hợp âm** (mọi chuỗi `[...]`): thay bằng rỗng nếu hợp âm nằm giữa/sát chữ (`Hallelu[G]jah` → `Hallelujah`, `Gô-gô-[Am]tha` → `Gô-gô-tha`) và bằng 1 dấu cách nếu nó đứng giữa hai từ; sau đó **gộp nhiều dấu cách thành 1**. Trường hợp âm tiết bị tách vì hợp âm (`Ha- lê-lu- gia!`) → ghép lại thành `Ha-lê-lu-gia!` (quy tắc: dấu gạch nối theo sau bởi dấu cách rồi chữ thường → bỏ dấu cách).
3. **Bỏ nhãn** (chỉ khi cả dòng là nhãn hoặc nhãn đứng đầu dòng): `Verse N`, `Chorus`, `Bridge`, `Câu N`, `Điệp khúc`, `ĐK`, `Bài N:`, `Hold for …`, `(Rall) Ending` (cũng bỏ nếu dính cuối dòng lời), ghi chú trong ngoặc về hợp âm. Ghi nhớ **loại đoạn** (verse/chorus/bridge) để dùng cho "DK:".
4. **Bỏ số mở đầu khổ** `^\d+\.\s*` ở dòng đầu mỗi khổ.
5. **Không sửa chính tả/dấu/tên riêng** của người dùng (ví dụ giữ `năng ực`, `tưng tưng sáng`, `chỗ hóc Đá`, `Ha-lê-lu-ja` lẫn `Ha-lê-lu-gia`/`Halelugia`, `Jê-sus` lẫn `Giê-xu`). Chỉ chuẩn hóa **khoảng trắng** (gộp dấu cách đôi). Các nghi vấn lỗi gõ được **liệt kê trong báo cáo** để người dùng tự quyết (không tự sửa).
6. **Giữ nguyên thứ tự và các lần lặp** người dùng đưa (không cắt/ghép/thêm lời). Nếu người dùng đưa Điệp khúc nhiều lần thì có nhiều lần.
7. Các cue trong ngoặc như `(Hey!)` **giữ lại** (là lời hát), còn `(x2)` hiểu là "hát lặp lại đoạn đó 2 lần" → **nhân đôi đoạn** (nếu `(x2)` nằm cuối đoạn điệp khúc thì lặp cả điệp khúc; ghi giả định này vào báo cáo và cho người dùng bật/tắt).
8. Dòng trống trong lời = ngắt "khối". **Các khối liền nhau thuộc cùng một khổ (verse) phải được gộp thành MỘT section khi chia slide** để thuật toán cân bằng hoạt động (tránh sinh slide chỉ có 1 dòng lẻ). Điệp khúc cũng gộp các khối của nó thành một section.

### 4.3 Điệp khúc
- Đánh dấu **"DK: "** ở đầu **câu đầu tiên của điệp khúc**, mỗi lần điệp khúc xuất hiện (kể cả khi lặp lại). Chỉ câu đầu của đoạn, **không** đặt "DK:" ở các câu sau, không đặt ở mọi slide của điệp khúc.
- Chỉ đánh dấu DK khi người dùng đã đánh dấu (nhãn `Chorus`, `Điệp khúc`, `ĐK`, `DK`). Nếu người dùng không đánh dấu (ví dụ Bài 2 tuần 22/11) thì **không tự thêm "DK:"**.
- Chuỗi "DK: " cộng vào độ dài dòng khi đo xuống dòng.

### 4.4 Slide tiêu đề bài
Mỗi bài bắt đầu bằng 1 slide tiêu đề **"Song 1", "Song 2", …** (theo số thứ tự bài, màu accent1). Cho phép chuyển sang dùng tên bài hát nếu người dùng bật tùy chọn.

---------------------------------------------------------------------

## 5. PHẦN 1 — Thuật toán chia slide lời bài hát (chi tiết)

### 5.1 Quy tắc bắt buộc (không tràn viền)
- Vùng chữ an toàn: **rộng 10598494 EMU** (lề trái/phải ≥ 796753), **cao từ y=900000 đến y=5950000**.
- Chữ **44pt**, căn giữa. Mỗi slide chứa **tối đa 4–5 dòng hiển thị**; lý tưởng ≥2 câu/slide.
- **Tổng số dòng hiển thị (kể cả dòng bị xuống dòng) ≤ 5** ở 44pt.
- **Nếu có bất kỳ câu nào bị xuống dòng thì slide chỉ được có tối đa 2 câu.**
- Nếu vẫn không chia được thì tách slide; **không hạ cỡ chữ dưới 40pt**; chỉ khi bất khả kháng mới hạ 44 → 40pt và áp dụng cho cả đoạn/slide đó. Ghi các slide hạ cỡ vào báo cáo.
- Không để chữ chạm/vượt mép slide, không bị cắt.

### 5.2 Đo xuống dòng (ước lượng)
Vì font "CMG Sans Medium" thường không có trên máy dựng, hãy dùng bộ đo đã **hiệu chỉnh theo các slide mẫu**:
- Đo bằng `PIL.ImageFont` với **DejaVu Sans Bold**, kích thước = `cỡ chữ × 10` pt (đo ở độ phân giải gấp 10 rồi chia 10).
- Độ rộng 1 chuỗi (pt) = `getlength(chuỗi)/10 × 0.9 + 2 × số_ký_tự` (hệ số **0.9** là hệ số hiệu chỉnh — khớp 34/35 slide mẫu; **+2pt/ký tự** là do `spc="200"`).
- Độ rộng khả dụng của textbox lời bài hát: `(10598494 − 182880)/12700 ≈ 820 pt` (182880 EMU = hai lề trong 91440).
- Xuống dòng theo kiểu **greedy theo từ** (tách theo dấu cách): thêm từ vào dòng hiện tại, nếu vượt độ rộng và dòng không rỗng thì sang dòng mới.
- Nên cho phép người dùng cấu hình hệ số hiệu chỉnh và tải lên font thật (nếu có) để đo chính xác hơn.

### 5.3 Chia nhóm bằng quy hoạch động (cho từng section)
- Với mỗi section (verse/điệp khúc/bridge…) có `n` dòng, tính `dl[i]` = số dòng hiển thị của dòng i.
- Một nhóm liên tiếp `[i, j)` hợp lệ nếu: tổng `dl` ≤ 5; và nếu có dòng nào `dl>1` thì số câu ≤ 2.
- Tìm phân hoạch tối ưu theo **bộ khóa so sánh từ điển**: (1) **số nhóm ít nhất**; (2) **ít nhóm "chỉ 1 câu" nhất** (khi section có >1 câu); (3) **cân bằng nhất** = tổng bình phương tổng dòng hiển thị của mỗi nhóm nhỏ nhất.
- Thử cỡ chữ 44; nếu không phân hoạch được thì thử 40 (và ghi nhận hạ cỡ).
- **Không gộp các nhóm khác section** vào một slide (verse không dính điệp khúc).

### 5.4 Hình học 1 slide lời bài hát
- Số dòng hiển thị `L = tổng dl` của nhóm.
- Hệ số cao dòng (rút ra từ mẫu): **pitch = 1.77 × cỡ_chữ × 12700 EMU/dòng** (ở 44pt ≈ 989k EMU).
- Chiều cao textbox `h = L × pitch + 91440`.
- Textbox: `x = 796753`, `cx = 10598494`, **căn giữa theo chiều dọc**: `y = max(900000, (6858000 − h)/2)`.
- Textbox mỗi paragraph = một câu (mỗi dòng lời là 1 `<a:p>`).

---------------------------------------------------------------------

## 6. Tra Kinh Thánh (Phần 2 & Phần 3) — nguồn duy nhất

### 6.1 Nguồn bắt buộc
**Chỉ dùng `https://vietchristian.com/kinhthanh/`**, bản **"Bản Truyền Thống"** (mặc định, `btt`). **Không** lấy từ nguồn khác, **không** viết lại từ trí nhớ. Nếu không truy cập được nguồn này → **dừng và báo người dùng**, không tự thay bằng nguồn khác. Giữ nguyên chữ của bản dịch (kể cả "Chúa Jêsus", "nầy", "quí", "sanh"…), không sửa.

### 6.2 URL tra cứu (đã kiểm chứng)
`https://vietchristian.com/kinhthanh/tim.asp?btt/{chỉ_số_sách}/{chương}` hoặc `…/{chương}:{câu}` hoặc `…/{chương}:{câu_đầu}-{câu_cuối}`.
- **Chỉ số sách tính từ 0** (Sáng-thế Ký = 0 … Khải-huyền = 65). Ví dụ: `btt/41/15:11-31` = Lu-ca 15:11-31; `btt/44/5:8` = Rô-ma 5:8; `btt/61/4:9` = 1 Giăng 4:9; `btt/23/29:11` = Giê-rê-mi 29:11; `btt/18/91` = Thi-thiên 91; `btt/13/20` = 2 Sử-ký 20; `btt/54/2:15` = 2 Ti-mô-thê 2:15.
- Trang trả về HTML UTF-8. Tiêu đề (`<h1>`) cho biết tên sách đúng như site viết (dùng để **xác minh đã tra đúng sách/chương**; nếu `<h1>` không khớp địa chỉ yêu cầu thì báo lỗi).

### 6.3 Danh sách 66 sách (thứ tự = chỉ số 0-based) và tên hiển thị của site
0 Sáng-thế Ký · 1 Xuất Ê-díp-tô Ký · 2 Lê-vi Ký · 3 Dân-số Ký · 4 Phục-truyền Luật-lệ Ký · 5 Giô-suê · 6 Các Quan Xét · 7 Ru-tơ · 8 1 Sa-mu-ên · 9 2 Sa-mu-ên · 10 1 Các Vua · 11 2 Các Vua · 12 1 Sử-ký · 13 2 Sử-ký · 14 E-xơ-ra · 15 Nê-hê-mi · 16 Ê-xơ-tê · 17 Gióp · 18 Thi-thiên · 19 Châm-ngôn · 20 Truyền-đạo · 21 Nhã-ca · 22 Ê-sai · 23 Giê-rê-mi · 24 Ca-thương · 25 Ê-xê-chi-ên · 26 Đa-ni-ên · 27 Ô-sê · 28 Giô-ên · 29 A-mốt · 30 Áp-đia · 31 Giô-na · 32 Mi-chê · 33 Na-hum · 34 Ha-ba-cúc · 35 Sô-phô-ni · 36 A-ghê · 37 Xa-cha-ri · 38 Ma-la-chi · 39 Ma-thi-ơ · 40 Mác · 41 Lu-ca · 42 Giăng · 43 Công-vụ các Sứ-đồ · 44 Rô-ma · 45 1 Cô-rinh-tô · 46 2 Cô-rinh-tô · 47 Ga-la-ti · 48 Ê-phê-sô · 49 Phi-líp · 50 Cô-lô-se · 51 1 Tê-sa-lô-ni-ca · 52 2 Tê-sa-lô-ni-ca · 53 1 Ti-mô-thê · 54 2 Ti-mô-thê · 55 Tít · 56 Phi-lê-môn · 57 Hê-bơ-rơ · 58 Gia-cơ · 59 1 Phi-e-rơ · 60 2 Phi-e-rơ · 61 1 Giăng · 62 2 Giăng · 63 3 Giăng · 64 Giu-đe · 65 Khải-huyền.

### 6.4 Bộ nhận dạng địa chỉ (rất quan trọng — người dùng gõ tắt, không dấu, sai chính tả)
Phải xây **bảng bí danh** (alias) cho từng sách, so khớp **không phân biệt hoa thường, bỏ dấu tiếng Việt, bỏ gạch nối/khoảng trắng thừa**. Ví dụ đã gặp thực tế và cách hiểu đúng:
| Người dùng gõ | Hiểu là |
|---|---|
| `Luca 15:11-31` | Lu-ca 15:11-31 |
| `Rôma 5:8` | Rô-ma 5:8 |
| `I giăng 4:9`, `Ị Giăng 5:1-18`, `1 Giăng` | 1 Giăng (chữ "I"/"Ị"/"1" đầu = số 1) |
| `II Tymothy 2:15` | 2 Ti-mô-thê 2:15 |
| `II Phiero 3:9` | 2 Phi-e-rơ 3:9 |
| `II sử ký đoan 20` | 2 Sử-ký chương 20 |
| `Giacơ 5:7` | Gia-cơ 5:7 |
| `Cvu 6:4` | Công-vụ các Sứ-đồ 6:4 |
| `Khai huyen 12:11` | Khải-huyền 12:11 |
| `Êphêsô 6:17` | Ê-phê-sô 6:17 |
| `Hêbơrơ 2:14` | Hê-bơ-rơ 2:14 |
| `Giêremi 29:11`, `Giê re mi 31:3` | Giê-rê-mi |
| `Thi Thiên 91` | Thi-thiên chương 91 |
| `I Tesalonica 5:17` | 1 Tê-sa-lô-ni-ca 5:17 |
- Tiền tố số: `I/Ị/1`, `II/2`, `III/3` (kể cả viết liền `1Giăng`, `I.Giăng`).
- Hậu tố chương: `đoạn N`, `đoan N`, `chương N`, `ch N` = cả chương N.
- Dạng địa chỉ: `Sách C` (cả chương), `Sách C:V` (1 câu), `Sách C:V1-V2` (khoảng câu), có thể nhiều địa chỉ mỗi dòng/ngăn cách bằng `;` hoặc xuống dòng.
- **Khi không nhận dạng chắc chắn (độ tin cậy thấp) → hiện gợi ý "Ý bạn là…?" và yêu cầu xác nhận**; nếu không có người xác nhận thì chọn khớp gần nhất và **ghi rõ trong báo cáo** chỗ đã giả định.
- Tên sách hiển thị trên ô tham chiếu = **tên theo site** (vd "Lu-ca 15:11-31", "Rô-ma 5:8", "1 Giăng 4:9", "Công-vụ các Sứ-đồ 6:4", "Giê-rê-mi 29:11"), kèm khoảng câu như người dùng yêu cầu.

### 6.5 Trích xuất nội dung câu từ HTML
- Câu nằm trong **một phần tử cha chung** chứa các thẻ `<sup>` là **số câu** (chỉ số nguyên); văn bản của câu là các text-node/`<i>/<b>/<span>/<a>` đứng **sau** mỗi `<sup>` cho đến `<sup>` kế tiếp; dừng ở chuỗi `@ KinhThanh.app`.
- Lấy danh sách `sup` mà nội dung khớp `^\d+$`, lấy `parentElement` của phần tử đầu, duyệt `childNodes` theo thứ tự. **Bỏ qua phần `<script>`, menu, "Gửi Tin Nhắn", đoạn thanh điều hướng**.
- Gộp khoảng trắng (`\s+` → 1 dấu cách), `trim`. Giữ nguyên dấu chấm câu/dấu chấm phẩy của site, kể cả chữ cái đầu viết thường của câu bị cắt giữa dòng (ví dụ "cầu nguyện không thôi," ở 1 Tê-sa-lô-ni-ca 5:17).
- `<meta name="description">` chứa 1 câu (với địa chỉ 1 câu) — dùng làm **kiểm chứng chéo** với phần thân.
- Sau khi tra, **hiển thị bảng "địa chỉ → số câu → nguyên văn"** cho người dùng xác nhận trước khi dựng slide. Lưu cache (kèm ngày tra) để dùng lại.

### 6.6 Lưu ý về mạng (bài học đã gặp) — backend tra cứu, cache vào `bible_verses`, KHÔNG gọi AI
- Công cụ đọc web chung của trợ lý đã bị từ chối truy cập trang này; **trình duyệt thật** thì vào được. App chạy trên máy người dùng nên dùng `httpx` trực tiếp; nếu bị chặn (403/captcha/yêu cầu duyệt site) thì **chuyển sang trình duyệt headless/được cấp quyền** và tra bằng `fetch('/kinhthanh/tim.asp?…')` cùng origin rồi parse. Nếu cả hai đều thất bại → dừng và báo, **cho phép người dùng dán tay văn bản** (đánh dấu "dán tay, không từ vietchristian") thay vì tự lấy nguồn khác.
- Đặt giới hạn tốc độ nhẹ (vài request/giây), gửi User-Agent chung chung (không gửi email người dùng).

---------------------------------------------------------------------

## 7. PHẦN 2 — Kinh Thánh đối đáp

> **Cập nhật đầu vào (app web):** chọn từ Kinh Thánh (sách/chương/khoảng câu + checkbox) hoặc dán văn bản; xem mục 1 bước 4. Các quy tắc slide bên dưới giữ nguyên.

- 1 slide tiêu đề **"KINH THÁNH ĐỐI ĐÁP"** (copy slide mẫu 30).
- Đầu vào có 2 dạng:
  1. **Văn bản dán sẵn, mỗi câu 1 dòng** (có thể có dòng trống ngăn giữa các đoạn Kinh Thánh; có thể thiếu số câu). Dùng nguyên văn.
  2. **Chỉ có địa chỉ** (vd "Thi Thiên 91", "I Giăng đoạn 5") → tra toàn bộ chương theo mục 6; mỗi câu một slide.
- **Mỗi slide đúng 1 câu**, bắt đầu bằng **số câu** + dấu cách (vd `1 Người nào ở nơi kín đáo…`). Số câu:
  - Với chương tra từ site: dùng **số câu Kinh Thánh thật**.
  - Với văn bản dán tay không có số: **đánh số liên tục 1..N theo thứ tự đọc** (và ghi giả định này vào báo cáo; cho người dùng chọn kiểu đánh số).
  - Nếu người dùng đã có số câu thì giữ nguyên.
- Chữ: **42pt**, đậm, trắng, căn giữa, giãn dòng 150%, **nghiêng như mẫu**; textbox **full-width** (x=0, cx=12192000), **bắt đầu y = 1501741**. Dùng slide mẫu 31 (overlay alpha ≈ 50%, ảnh image3).
- Nếu câu quá dài đến mức tràn: **hạ cỡ chữ riêng cho slide đó theo chuỗi 42 → 36 → 32pt**, **không tách câu sang slide khác**.
- Điều kiện vừa: `y + n × pitch(cỡ) + 91440 ≤ 5950000`, với `n` = số dòng hiển thị ước lượng ở độ rộng `(12192000−182880)/12700 ≈ 945.6pt`; cùng bộ đo và pitch (1.77×cỡ×12700) như mục 5. (Đã dùng: pitch ở 42pt ≈ 940k EMU.)
- Ghi lại các slide hạ cỡ để báo cáo.

---------------------------------------------------------------------

## 8. PHẦN 3 — Bài giảng / Câu gốc

> **Cập nhật đầu vào (app web):** không nhập văn bản tự do làm nguồn chính. Mỗi đoạn được chọn bằng UI: sách → chương → câu từ–đến (+ checkbox từng câu, mục 1 bước 5). Tập câu đã tick quyết định các slide; nhãn ô tham chiếu tự sinh từ khoảng câu thực chọn (câu liên tục → `C:V1-V2`, rời rạc → `C:V1,V3,V5-6`), sửa tay được. Văn bản câu lấy từ bảng cache `bible_verses`. Các quy tắc hình học/cỡ chữ bên dưới giữ nguyên.

- 1 slide tiêu đề **"BÀI GIẢNG"** (copy slide 54; cỡ 36pt).
- Với **mỗi địa chỉ** người dùng đưa: tra từng câu (mục 6) → **mỗi slide đúng 1 câu**: `số câu` + dấu cách + nguyên văn.
  - Địa chỉ 1 câu → 1 slide. Khoảng `C:V1-V2` → (V2−V1+1) slide. Cả chương → mỗi câu 1 slide (có thể 20–40 slide; **hỏi xác nhận** nếu >15 slide, vì có thể người dùng chỉ muốn một đoạn).
- Dùng slide mẫu 55 (overlay ≈ 50%, image3). Chữ: **42pt** (có thể giảm), đậm, trắng, căn giữa, giãn dòng 150%, nghiêng như mẫu, textbox full-width, **bắt đầu y = 1076225**.
- **Ô tham chiếu** (giống slide 55–66 mẫu): hình chữ nhật **viền trắng, không tô nền** bao quanh textbox chữ **32pt đậm trắng căn giữa** ghi **địa chỉ cả đoạn** (vd `1 Giăng 5:1-18`, `Giăng 14:13`, `2 Sử-ký 20`) — **địa chỉ cả đoạn, không phải riêng từng câu**. Vị trí mẫu: rectangle `off=(3447393, 5557807) ext=(5255173, 933632)` (căn giữa ngang), textbox tham chiếu theo slide mẫu (quy định gốc: (615658, 5557806) cỡ 10960681×742767). **Copy hình học từ slide mẫu**.
  - **Nếu địa chỉ dài** làm chữ vượt khung (ví dụ `1 Tê-sa-lô-ni-ca 5:17`, `Công-vụ các Sứ-đồ 6:4`): **nới rộng hình chữ nhật, giữ căn giữa**: ước lượng bề rộng chữ ở 32pt bằng bộ đo mục 5.2 → `rộng_khung = (rộng_chữ + 70pt) × 12700`; nếu lớn hơn 5255173 thì `x = (12192000 − rộng_khung)/2`, `cx = rộng_khung`.
- **Cỡ chữ & vị trí (chuỗi ưu tiên)**:
  1. Thử 42pt tại `y = 1076225`: vừa nếu `y + n×pitch(42) + 91440 ≤ 5457807` (đáy phải **không chạm ô tham chiếu**, chừa ≥ ~100000 EMU).
  2. Không vừa → **nâng chữ lên `y = 900000`** và thử **36 → 32 → 30 → 28pt**, vừa nếu `900000 + n×pitch + 91440 ≤ 5350000`.
  3. Quy định gốc cho phép 42→36; các cỡ **32/30/28 là ngoại lệ bất khả kháng** → **luôn nêu rõ trong báo cáo** slide nào dùng <36pt (ví dụ câu rất dài như 2 Sử-ký 20:20 phải xuống 28pt).
- **Không chồng chữ lên ô tham chiếu**, không chạm mép.
- Các địa chỉ khác nhau đặt **liền nhau theo đúng thứ tự người dùng liệt kê**; không gộp/bỏ.

---------------------------------------------------------------------

## 9. Tình huống mơ hồ → xử lý bằng UI (không đoán lặng lẽ, không AI)

1. Bài hát chưa có lời → cảnh báo đỏ ở khối Phần 1, chặn Generate trừ khi tick "bỏ qua lời bài này".
2. Địa chỉ nhập nhanh độ tin cậy thấp → hiện gợi ý "Ý bạn là…?" (chọn từ danh sách sách gần nhất theo khoảng cách chuỗi không dấu), người dùng bấm xác nhận.
3. Cả chương dài (>15 câu ở Phần 3) → hiện số slide dự kiến và yêu cầu xác nhận hoặc chọn khoảng câu.
4. Phần 2 dán tay không có số → mặc định đánh số 1..N, cho đổi sang số câu thật.
5. `(x2)`, cue, nhãn mơ hồ → áp dụng mặc định mục 4.2, hiện trong "Giả định" của báo cáo, có công tắc tắt/bật.
6. Không tải được Kinh Thánh từ vietchristian.com → báo lỗi rõ, chặn Generate cho đoạn đó, cho phép "dán tay" (đánh dấu source=manual, ghi vào báo cáo). Không bao giờ tự lấy nguồn khác.
7. Template thiếu slide vai trò nào → cho chọn slide mẫu thay thế trong màn hình template.
8. Yêu cầu giao diện khác mẫu → không hỗ trợ (không thiết kế lại).

---------------------------------------------------------------------

## 10. Kiểm tra trước khi giao (tự động, bắt buộc)

1. **Render**: LibreOffice headless → PDF → PNG (`pdftoppm`, ~40–50 dpi cho lưới xem nhanh; 150 dpi khi soi chi tiết) → ghép **lưới thumbnail (4×5)** có đánh số slide để người dùng/AI xem lướt **từng slide**. Kiểm tra: không chữ nào tràn viền hoặc bị cắt; không chồng ô tham chiếu ở Phần 3; chữ đọc rõ trên nền. Render dùng **font dự phòng (DejaVu Sans) rộng hơn font thật** nên là trường hợp xấu nhất; ghi chú điều này cho người dùng.
2. **Kiểm đếm**: số bài hát; số slide từng phần; số câu Phần 2 và Phần 3 khớp dữ liệu; tổng số slide = bìa + (6 tiêu đề bài + slide lời) + (1 + số câu Phần 2) + (1 + số câu Phần 3). Slide ranh giới phần (đầu/cuối) in ra để người dùng thấy.
3. **Soát nội dung**: so sánh nguyên văn Phần 2/3 với dữ liệu nguồn đã tra (so chuỗi 100%); soát dấu thanh; grep chữ placeholder (`lorem`, `ipsum`, `TODO`, `[insert`, "Giăng 1:12-13" còn sót của mẫu).
4. **Validate OOXML** (mục 3.9) — báo "mở được bằng PowerPoint". Nếu có lỗi thì sửa ở bộ sinh, **không** sửa tay file đã nén.
5. **Quét hình học**: mọi textbox nằm trong vùng an toàn (Phần 1: x∈[796753, 11395247], y∈[900000, 5950000]); Phần 2: y ≥ 1501741 và đáy ≤ 5950000; Phần 3: đáy ≤ 5457807 (hoặc ≤ 5350000 khi nâng lên y=900000).
6. **Test tự động** (pytest): làm sạch hợp âm (mọi ví dụ ở mục 4), gộp âm tiết `Ha- lê-lu- gia`, bỏ nhãn/số, "DK:", nhân đôi (x2); parser địa chỉ (mọi dòng bảng ở 6.4); thuật toán chia nhóm (không nhóm nào >5 dòng; nhóm có dòng wrap ≤2 câu); cỡ chữ chuỗi; nới rộng ô tham chiếu; dựng thử file và validate.

---------------------------------------------------------------------

## 11. Báo cáo khi giao (hiển thị và lưu)

Ngắn gọn, tiếng Việt, gồm:
- **Tổng số slide** và phân bổ: bìa / Phần 1 (mỗi bài bao nhiêu slide) / Phần 2 / Phần 3.
- **Các slide đã phải hạ cỡ chữ** (số slide, phần, cỡ chữ; nêu riêng slide <36pt).
- **Nguồn Phần 2 & 3** (link vietchristian.com + ngày tra; đánh dấu phần dán tay nếu có).
- **Các giả định đã dùng** (cách hiểu địa chỉ viết sai chính tả, (x2), cách đánh số câu, cả chương vs đoạn, tên file/ngày).
- **Các chỗ nghi lỗi chính tả trong lời bài hát** (chỉ nêu, không tự sửa).
- **Lưu ý render**: ảnh kiểm tra dùng font dự phòng nên khi mở bằng PowerPoint với font CMG Sans Medium chữ sẽ gọn hơn.
- Một bước tiếp theo hợp lý (nếu có).
- Link tải file `Thờ Phượng_<ngày.tháng.năm>.pptx`.

---------------------------------------------------------------------

## 12. Ràng buộc & quy tắc "đừng làm" (tổng hợp)

- Không tự thiết kế lại giao diện; không thay font; không đổi ảnh nền/màu; không bỏ hộp đen.
- Không tự thêm/bớt/sửa lời bài hát; không tự sửa chính tả; không tự tìm/sinh lời bài hát (bản quyền).
- Không lấy Kinh Thánh từ nguồn khác hoặc từ trí nhớ; không sửa chữ bản dịch.
- Không tách 1 câu Kinh Thánh sang nhiều slide (Phần 2, 3); không gộp nhiều câu vào 1 slide.
- Không hạ cỡ chữ lời bài hát dưới 40pt; Phần 2: 42→36→32; Phần 3: 42→36→(32/30/28 chỉ ngoại lệ, phải báo).
- Không dùng `python-pptx` để gán text (mất định dạng); không round-trip XML qua `xml.etree`; không đổi thứ tự con của `<p:presentation>`; không quên xóa `sectionLst`.
- Không đưa email/thông tin cá nhân của người dùng vào request tới trang web.
- Không ghi đè file gốc của người dùng; luôn làm trên bản sao.
- Không để nhãn `Verse/Chorus/Bridge/Câu N`, số `1.`, `(Rall) Ending`, `Hold for 1 measure`, hợp âm hay chữ placeholder của mẫu còn trên slide.

---------------------------------------------------------------------

## 13. Ví dụ đối chiếu (từ 3 tuần đã làm — dùng làm test chấp nhận)

1. **Tuần 1/11→8/11** (6 bài, Phần 2 = 12 câu Giăng 3 + 1 Giăng 4, Phần 3 = Lu-ca 15:11-31, Rô-ma 5:8, 1 Giăng 4:9, Giê-rê-mi 29:11, 31:3): 92 slide. Phần 2 đánh số 1–12 (văn bản dán không có số). Câu hạ cỡ: Phần 2 câu 9; Phần 3 Lu-ca 15:29, Giê-rê-mi 29:11, 31:3 (36pt).
2. **Tuần 15/11** (6 bài có hợp âm; Phần 2 = Thi-thiên 91 (16 câu, số câu thật); Phần 3 = 1 Tê-sa-lô-ni-ca 5:17, Công-vụ các Sứ-đồ 6:4, Khải-huyền 12:11, Hê-bơ-rơ 2:14, Lu-ca 10:17, Giăng 14:13, Ê-phê-sô 6:17, Thi-thiên 22:3, 2 Sử-ký 20 cả chương (37 slide)): 119 slide; 2 Sử-ký 20:20 phải hạ 28pt; ô tham chiếu "1 Tê-sa-lô-ni-ca 5:17" nới rộng.
3. **Tuần 22/11** (6 bài; Phần 2 = 1 Giăng 5 (21 câu); Phần 3 = 1 Giăng 5:1-18, 2 Ti-mô-thê 2:15, Gia-cơ 5:7, 2 Phi-e-rơ 3:9): 112 slide; Bài 4 có 5 khổ xen điệp khúc 4 dòng lặp; Bài 5 có 4 khổ mỗi khổ 2 khối + điệp khúc 2 khối (gộp thành 1 section); Bài 2 không có "DK:" vì người dùng không đánh dấu; Bài 6 có hợp âm giữa chữ (`Hallelu[G]jah`).

Ứng dụng đạt yêu cầu khi tái tạo được các kết quả tương đương cho 3 bộ dữ liệu trên (cùng số slide, cùng quy tắc hạ cỡ, không tràn viền).

---------------------------------------------------------------------

## 14. Thứ tự triển khai đề xuất

1. Khởi tạo monorepo (`/web` React+Vite+TS, `/api` FastAPI, `/supabase` migrations + seed), docker-compose, `.env.example` (SUPABASE_URL, SUPABASE_ANON_KEY cho web; SUPABASE_SERVICE_KEY chỉ cho api).
2. Migration Supabase + seed `bible_books` (66 sách, alias) + Auth + bucket.
3. Bộ phân tích template + bộ dựng .pptx từ SlideSpec (mục 3) → mở được trong PowerPoint/LibreOffice (test với dữ liệu cứng).
4. Bộ làm sạch lời + chia slide + đo chữ (mục 4, 5) + test; API `/songs/parse`.
5. Thư viện bài hát (UI nhập lời + live preview).
6. Bộ tra Kinh Thánh + cache + prefetch + nhận dạng địa chỉ (mục 6) + trang Kinh Thánh.
7. Phần 2, Phần 3 (mục 7, 8) với UI chọn sách/chương/khoảng câu + checkbox từng câu.
8. Màn hình "Tạo slide tuần này" (mục 1) + preview React từ SlideSpec + chỉnh tay + Generate + báo cáo + lịch sử.
9. Kiểm tra tự động (mục 10), test chấp nhận 3 tuần (mục 13), tài liệu chạy local.

Hãy bắt đầu bằng việc **hỏi tôi file .pptx mẫu và 3 bộ dữ liệu ở mục 13** (nếu chưa có trong repo), rồi lập kế hoạch chi tiết trước khi viết code.
