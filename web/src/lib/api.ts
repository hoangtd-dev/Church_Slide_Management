import type {
  Book,
  Chapter,
  GeneratedDeck,
  Issue,
  ParsedReference,
  ParsedSong,
  Preview,
  RenderedGrids,
  ServiceConfig,
  SlideRole,
  Song,
  SongInput,
  SongLibrary,
  SongPreview,
  TemplateDetail,
  User,
} from './types'

// Trình duyệt gọi thẳng server. Địa chỉ gắn vào lúc build bằng VITE_API_URL.
const CONFIGURED_URL = import.meta.env.VITE_API_URL?.replace(/\/+$/, '')
const LOCAL_PORT = 8000
const LOCAL_HOSTS = ['localhost', '127.0.0.1']
const NETWORK_ERROR = 'Không kết nối được máy chủ API.'
const NOT_CONFIGURED =
  'Trang web chưa có địa chỉ server. Đặt biến VITE_API_URL rồi build (deploy) lại trang web.'

/**
 * Không cấu hình chỉ dùng được khi chạy trên máy: cổng 8000, cùng tên máy với trang web. Mở
 * bằng `localhost` hay `127.0.0.1` thì API cũng theo tên đó, nên cookie đăng nhập luôn được gửi.
 */
function serverUrl() {
  if (CONFIGURED_URL) return CONFIGURED_URL
  const { protocol, hostname } = window.location
  // Trên tên miền thật, đoán cổng 8000 sẽ làm yêu cầu treo mãi: báo lỗi ngay.
  if (!LOCAL_HOSTS.includes(hostname)) throw new ApiError(NOT_CONFIGURED, 0, 'config', null)
  return `${protocol}//${hostname}:${LOCAL_PORT}`
}

/** Đường dẫn do API trả về (ví dụ ảnh nền) thành địa chỉ trình duyệt tải được. */
export const apiUrl = (path: string) => `${serverUrl()}${path}`

/** null nếu máy chủ không trả JSON (ví dụ trang lỗi của hosting). */
function parseJson(text: string) {
  try {
    return text ? JSON.parse(text) : null
  } catch {
    return null
  }
}

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code: string,
    readonly details: unknown,
  ) {
    super(message)
  }

  get issues(): Issue[] {
    return this.code === 'blocked' && Array.isArray(this.details) ? (this.details as Issue[]) : []
  }
}

async function request<T>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const headers = new Headers(init.headers)
  let body = init.body
  if (init.json !== undefined) {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(init.json)
  }

  const url = apiUrl(path)
  let response: Response
  try {
    // `include`: server ở địa chỉ khác trang web, cookie đăng nhập vẫn phải được gửi.
    response = await fetch(url, { ...init, headers, body, credentials: 'include' })
  } catch (error) {
    if (init.signal?.aborted) throw error
    throw new ApiError(NETWORK_ERROR, 0, 'network', null)
  }
  const text = await response.text()
  const payload = parseJson(text)
  if (!response.ok) {
    // 502-504: lớp phía trước server (cân bằng tải, hosting) không tới được nó.
    const gateway = response.status >= 502 && response.status <= 504
    throw new ApiError(
      payload?.message ?? (gateway ? NETWORK_ERROR : `Lỗi ${response.status}`),
      response.status,
      payload?.code ?? 'error',
      payload?.details,
    )
  }
  return payload as T
}

function upload<T>(method: 'POST' | 'PUT', path: string, file: Blob, name: string): Promise<T> {
  const body = new FormData()
  body.append('file', file, name)
  return request<T>(path, { method, body })
}

export const api = {
  auth: {
    me: () => request<User>('/auth/me'),
    login: (username: string, password: string) =>
      request<User>('/auth/login', { method: 'POST', json: { username, password } }),
    logout: () => request<null>('/auth/logout', { method: 'POST' }),
  },
  template: {
    get: () => request<TemplateDetail | null>('/template'),
    replace: (file: File) => upload<TemplateDetail>('PUT', '/template', file, file.name),
    reanalyze: () => request<TemplateDetail>('/template/analyze', { method: 'POST' }),
    saveRoles: (role_map: Partial<Record<SlideRole, number>>) =>
      request<TemplateDetail>('/template/role-map', { method: 'PUT', json: { role_map } }),
  },
  songs: {
    list: () => request<SongLibrary>('/songs'),
    create: (song: SongInput) => request<Song>('/songs', { method: 'POST', json: song }),
    importMany: (songs: SongInput[]) =>
      request<Song[]>('/songs/import', { method: 'POST', json: { songs } }),
    update: (id: string, song: SongInput) =>
      request<Song>(`/songs/${id}`, { method: 'PUT', json: song }),
    remove: (id: string) => request<null>(`/songs/${id}`, { method: 'DELETE' }),
    parse: (raw: string, parsed: ParsedSong | null, signal?: AbortSignal) =>
      request<SongPreview>('/songs/parse', { method: 'POST', json: { raw, parsed }, signal }),
  },
  bible: {
    books: () => request<Book[]>('/bible/books'),
    chapter: (book: number, chapter: number) =>
      request<Chapter>(`/bible/chapter?book=${book}&chapter=${chapter}`),
    parseReference: (text: string) =>
      request<ParsedReference[]>('/bible/parse-reference', { method: 'POST', json: { text } }),
  },
  services: {
    preview: (config: ServiceConfig, signal?: AbortSignal) =>
      request<Preview>('/services/preview', { method: 'POST', json: { config }, signal }),
    generate: (config: ServiceConfig) =>
      request<GeneratedDeck>('/services/generate', { method: 'POST', json: { config } }),
    render: (deck: Blob) =>
      upload<RenderedGrids>('POST', '/services/render', deck, 'service.pptx'),
  },
}
