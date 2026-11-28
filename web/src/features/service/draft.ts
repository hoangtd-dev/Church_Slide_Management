/** Trạng thái bản nháp của wizard và cách chuyển nó thành cấu hình gửi backend. */
import { defaultFileName, nextSunday } from '../../lib/date'
import type { PassageConfig, ReadingConfig, ServiceConfig } from '../../lib/types'

export interface PassageDraft extends PassageConfig {
  /** Đã bấm "Tải câu"; chỉ đoạn đã tải mới được đưa vào slide. */
  loaded: boolean
  /** Gợi ý chờ xác nhận khi địa chỉ nhập nhanh không chắc chắn. */
  pending: { input: string; suggestions: { book_idx: number; name: string }[] } | null
}

export interface ReadingDraft extends Omit<ReadingConfig, 'passages'> {
  passages: PassageDraft[]
}

export interface Draft extends Omit<ServiceConfig, 'part2' | 'part3'> {
  part2: ReadingDraft
  part3: PassageDraft[]
  /** false = tên file đi theo ngày. */
  customFileName: boolean
}

export const emptyReading = (): ReadingDraft => ({
  mode: 'bible',
  passages: [],
  pasted: '',
  excluded: [],
})

export const newPassage = (values: Partial<PassageDraft> = {}): PassageDraft => ({
  id: crypto.randomUUID(),
  book_idx: 42,
  chapter: 1,
  v_from: null,
  v_to: null,
  selected_verses: [],
  label: null,
  confirmed_long: false,
  loaded: false,
  pending: null,
  ...values,
})

export const newDraft = (): Draft => {
  const date = nextSunday()
  return {
    service_date: date,
    file_name: defaultFileName(date),
    customFileName: false,
    options: { cover_text: false, cover_title: '' },
    songs: [],
    part2: emptyReading(),
    part3: [],
    overrides: {},
  }
}

/** Đoạn đã tải câu, đã xác nhận tên sách và có ít nhất một câu được chọn. */
const readyPassages = (passages: PassageDraft[]): PassageConfig[] =>
  passages
    .filter((p) => p.loaded && !p.pending && p.selected_verses.length > 0)
    .map(({ loaded: _loaded, pending: _pending, ...passage }) => passage)

function toReading(part2: ReadingDraft): ReadingConfig | null {
  if (part2.mode === 'paste')
    return part2.pasted.trim() ? { ...part2, passages: [] } : null
  const passages = readyPassages(part2.passages)
  return passages.length ? { ...part2, passages } : null
}

export function toConfig(draft: Draft): ServiceConfig {
  const { customFileName: _custom, part2, part3, ...rest } = draft
  return { ...rest, part2: toReading(part2), part3: readyPassages(part3) }
}

function passageBlockers(part: number, passages: PassageDraft[]): string[] {
  const count = (test: (p: PassageDraft) => boolean) => passages.filter(test).length
  const pending = count((p) => !!p.pending)
  const unloaded = count((p) => !p.pending && !p.loaded)
  const empty = count((p) => p.loaded && !p.selected_verses.length)
  return [
    pending && `Phần ${part}: ${pending} địa chỉ chưa xác nhận tên sách.`,
    unloaded && `Phần ${part}: ${unloaded} đoạn chưa bấm “Tải câu”.`,
    empty && `Phần ${part}: ${empty} đoạn không chọn câu nào.`,
  ].filter((message): message is string => !!message)
}

/** Vấn đề chỉ frontend biết (đoạn chưa tải, địa chỉ chưa xác nhận…). */
export function draftBlockers(draft: Draft): string[] {
  const { part2, part3 } = draft
  return [
    ...(part2.mode === 'bible' ? passageBlockers(2, part2.passages) : []),
    ...passageBlockers(3, part3),
  ]
}

/** Dạng Phần 2 của bản nháp lưu trước khi cho chọn nhiều đoạn. */
interface LegacyReading {
  book_idx?: number | null
  chapter?: number | null
  verses?: number[]
  numbering?: string
}

/** Đưa bản nháp đọc từ trình duyệt về đúng dạng hiện tại. */
export function upgradeDraft(stored: object): Draft {
  const draft = { ...newDraft(), ...stored } as Draft
  const { book_idx, chapter, verses, numbering: _numbering, ...reading } = (draft.part2 ??
    {}) as ReadingDraft & LegacyReading
  const passages =
    reading.passages ??
    (book_idx != null && chapter != null && verses?.length
      ? [
          newPassage({
            book_idx,
            chapter,
            v_from: Math.min(...verses),
            v_to: Math.max(...verses),
            selected_verses: verses,
            loaded: true,
          }),
        ]
      : [])
  return { ...draft, part2: { ...emptyReading(), ...reading, passages } }
}
