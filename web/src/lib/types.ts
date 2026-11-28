/** Kiểu dữ liệu tương ứng với API backend (server/app/domain/models.py). */

export interface Rect {
  x: number
  y: number
  cx: number
  cy: number
}

export type SectionType = 'V' | 'DK' | 'BR'

export interface Section {
  type: SectionType
  lines: string[]
  repeat: number
}

export interface ParsedSong {
  sections: Section[]
  warnings: string[]
}

export interface Song {
  id: string
  title: string
  author: string | null
  raw_lyrics: string
  manual_override: boolean
  /** Phần lời đang lưu đã được người dùng duyệt. */
  approved: boolean
  /** Lời đã làm sạch (backend tính từ bản gốc hoặc bản sửa tay). */
  parsed: ParsedSong
  created_at: string
}

export interface SongInput {
  title: string
  author: string | null
  raw_lyrics: string
  /** null = phân tích tự động từ bản gốc. */
  manual_sections: Section[] | null
  /** Duyệt phần lời đang gửi lên. */
  approve: boolean
}

export interface StorageStatus {
  songs: number
  size_bytes: number
  limits: { max_songs: number; max_bytes: number }
  level: 'ok' | 'warning' | 'exceeded'
  message: string
}

export interface SongLibrary {
  songs: Song[]
  storage: StorageStatus
}

export interface SongChoice {
  song_id: string
  title_mode: 'song_n' | 'name'
  repeat_x2: boolean
  skip_lyrics: boolean
}

export interface ReadingConfig {
  mode: 'bible' | 'paste'
  passages: PassageConfig[]
  pasted: string
  excluded: number[]
}

export interface PassageConfig {
  id: string
  book_idx: number
  chapter: number
  v_from: number | null
  v_to: number | null
  selected_verses: number[]
  label: string | null
  confirmed_long: boolean
  /** Địa chỉ người dùng đã gõ ở ô nhập nhanh (ghi vào báo cáo). */
  source_input?: string | null
}

export interface SlideOverride {
  texts?: string[] | null
  size?: number | null
  merge_next?: number
  split_at?: number | null
}

interface ServiceOptions {
  cover_text: boolean
  cover_title: string
}

export interface ServiceConfig {
  service_date: string
  file_name: string
  options: ServiceOptions
  songs: SongChoice[]
  part2: ReadingConfig | null
  part3: PassageConfig[]
  overrides: Record<string, SlideOverride>
}

export type SlideRole =
  | 'cover'
  | 'song_title'
  | 'song_lyrics'
  | 'dd_title'
  | 'dd_verse'
  | 'sermon_title'
  | 'sermon_verse'

export interface Paragraph {
  text: string
  size: number
  italic: boolean
  color: string
}

interface TextStyle {
  size: number
  italic: boolean
  color: string
  font: string
}

export interface SlideSpec {
  key: string
  number: number
  part: number
  kind: SlideRole
  group: string
  bg_image: string | null
  overlay_alpha: number
  paragraphs: Paragraph[]
  textbox: Rect | null
  ref_label: string | null
  ref_rect: Rect | null
  ref_textbox: Rect | null
  ref_style: TextStyle | null
  lines: Rect[]
  line_count: number
  warnings: string[]
  shrunk: boolean
  edited: boolean
}

export interface Issue {
  code: string
  message: string
  severity: 'error' | 'warning'
  part: number | null
  ref: string | null
}

export interface RenderContext {
  slide_width: number
  slide_height: number
  theme_colors: Record<string, string>
  media: Record<string, string>
}

interface SlideCounts {
  total: number
  cover: number
  part1: number
  part2: number
  part3: number
  songs: { song_id: string; title: string; slides: number }[]
}

interface VerseTable {
  part: number
  passage_id: string | null
  label: string
  verses: { number: number | null; text: string }[]
}

export interface Preview {
  file_name: string
  slides: SlideSpec[]
  issues: Issue[]
  assumptions: string[]
  counts: SlideCounts
  tables: VerseTable[]
  render: RenderContext
}

export interface SongPreview {
  parsed: ParsedSong
  slides: SlideSpec[]
  issues: Issue[]
  render: RenderContext | null
}

export interface Report {
  file_name: string
  counts: SlideCounts
  boundaries: { part: number; first: number; last: number }[]
  shrunk: { number: number; part: number; size: number; label: string; exceptional: boolean }[]
  sources: { label: string; url: string | null; fetched_at: string | null; manual: boolean }[]
  assumptions: string[]
  spelling: Record<string, string[]>
  issues: Issue[]
  checks: string[]
  render_note: string
  next_step: string
}

export interface GeneratedDeck {
  file_name: string
  content_base64: string
  report: Report
  /** Server có tạo được ảnh kiểm tra hay không. */
  can_render: boolean
}

export interface RenderedGrids {
  images_base64: string[]
}

export interface Book {
  idx: number
  name: string
  chapters: number
  aliases: string[]
}

export interface Chapter {
  book_idx: number
  book_name: string
  chapter: number
  verses: { verse: number; text: string }[]
  url: string
  fetched_at: string
}

export interface ParsedReference {
  input: string
  book_idx: number | null
  book_name: string | null
  chapter: number | null
  verses: number[]
  confidence: number
  needs_confirmation: boolean
  suggestions: { book_idx: number; name: string; score: number }[]
  error: string | null
}

export interface Template {
  name: string
  /** Đổi mỗi khi tải file mẫu mới. */
  version: string
  analysis: {
    slides: { index: number; texts: string[]; bg_image: string | null; overlay_alpha: number }[]
    role_map: Partial<Record<SlideRole, number>>
  }
}

export interface TemplateDetail {
  template: Template
  media: Record<string, string>
  missing_roles: SlideRole[]
}

export interface User {
  username: string
}
