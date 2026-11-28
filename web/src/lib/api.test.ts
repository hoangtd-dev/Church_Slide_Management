import { afterEach, describe, expect, it, vi } from 'vitest'

async function loadApiUrl() {
  vi.resetModules()
  return (await import('./api')).apiUrl
}

describe('apiUrl', () => {
  afterEach(() => {
    vi.unstubAllEnvs()
    vi.unstubAllGlobals()
  })

  it.each(['localhost', '127.0.0.1'])('chạy trên máy: cổng 8000 cùng tên %s', async (hostname) => {
    vi.stubEnv('VITE_API_URL', '')
    vi.stubGlobal('window', { location: { protocol: 'http:', hostname } })
    const apiUrl = await loadApiUrl()
    expect(apiUrl('/songs')).toBe(`http://${hostname}:8000/songs`)
  })

  it('trên tên miền thật mà chưa cấu hình thì báo lỗi thay vì gọi một địa chỉ treo', async () => {
    vi.stubEnv('VITE_API_URL', '')
    vi.stubGlobal('window', { location: { protocol: 'https:', hostname: 'web.example.com' } })
    const apiUrl = await loadApiUrl()
    expect(() => apiUrl('/auth/me')).toThrow('VITE_API_URL')
  })

  it('dùng địa chỉ đã cấu hình, bỏ dấu / thừa', async () => {
    vi.stubEnv('VITE_API_URL', 'https://api.example.com/')
    const apiUrl = await loadApiUrl()
    expect(apiUrl('/songs')).toBe('https://api.example.com/songs')
  })
})
