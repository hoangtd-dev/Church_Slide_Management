"""Điểm vào cho Vercel, nền tảng cần một biến `app` ở cấp module.

Nơi khác chạy `uvicorn app.main:create_app --factory` (xem Dockerfile).
"""

from app.main import create_app

app = create_app()
