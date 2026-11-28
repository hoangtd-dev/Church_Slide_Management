import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // Giữ đúng cổng 5173: server chỉ nhận yêu cầu từ địa chỉ trang web đã khai báo.
  server: { port: 5173, strictPort: true },
})
