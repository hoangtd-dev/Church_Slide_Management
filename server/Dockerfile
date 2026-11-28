FROM python:3.12-slim

# LibreOffice + poppler để render kiểm tra; DejaVu là font dự phòng có tiếng Việt.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libreoffice-impress poppler-utils fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app app
COPY assets assets

# /srv/data giữ bài hát và template: khi deploy phải gắn ổ đĩa bền vào đây, ghi được bởi uid 1000.
RUN useradd --create-home --uid 1000 appuser && mkdir data && chown appuser data
USER appuser
ENV PORT=8000
EXPOSE 8000
# Một worker: giới hạn tốc độ tra Kinh Thánh nằm trong bộ nhớ tiến trình.
CMD ["sh", "-c", "exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port \"$PORT\""]
