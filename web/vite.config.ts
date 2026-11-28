import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

/** Chặn bản build sẽ không gọi được server, trước khi nó được đưa lên mạng. */
function checkServerUrl(url: string | undefined, deploying: boolean) {
  if (url && !/^https?:\/\//.test(url)) {
    throw new Error(`VITE_API_URL phải bắt đầu bằng https:// (đang là "${url}").`)
  }
  if (!url && deploying) {
    throw new Error('Thiếu VITE_API_URL: đặt địa chỉ server trong biến môi trường rồi deploy lại.')
  }
}

export default defineConfig(({ command, mode }) => {
  const url = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL
  checkServerUrl(url, command === 'build' && Boolean(process.env.VERCEL))
  return {
    plugins: [react(), tailwindcss()],
    // Giữ đúng cổng 5173: server chỉ nhận yêu cầu từ địa chỉ trang web đã khai báo.
    server: { port: 5173, strictPort: true },
  }
})
