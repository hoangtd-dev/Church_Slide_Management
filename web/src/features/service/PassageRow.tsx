import { useQuery } from '@tanstack/react-query'
import { ChevronDown, ChevronUp, Download, RotateCcw, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { BookSelect } from '../../components/BookSelect'
import { VerseChecklist } from '../../components/VerseChecklist'
import {
  Badge,
  Button,
  ErrorNotice,
  Field,
  IconButton,
  Notice,
  Spinner,
  Switch,
} from '../../components/ui'
import { api } from '../../lib/api'
import { queryKeys } from '../../lib/queries'
import { formatRanges, range } from '../../lib/text'
import type { Book } from '../../lib/types'
import type { PassageDraft } from './draft'

const LONG_PASSAGE = 15

export function PassageRow({
  passage,
  books,
  sermon,
  computedLabel,
  needsConfirmation,
  onChange,
  onRemove,
}: {
  passage: PassageDraft
  books: Book[]
  /** Đoạn của Phần 3: sửa được nhãn trên slide và phải xác nhận khi quá dài. */
  sermon: boolean
  /** Nhãn backend tự sinh từ các câu thực sự chọn. */
  computedLabel: string | undefined
  /** Backend báo đoạn dài chưa được xác nhận. */
  needsConfirmation: boolean
  onChange: (patch: Partial<PassageDraft>) => void
  onRemove: () => void
}) {
  const [expanded, setExpanded] = useState(!passage.loaded)
  const book = books.find((b) => b.idx === passage.book_idx)
  const chapter = useQuery({
    queryKey: queryKeys.chapter(passage.book_idx, passage.chapter),
    queryFn: () => api.bible.chapter(passage.book_idx, passage.chapter),
    enabled: passage.loaded && expanded,
    retry: false,
  })
  const verses = chapter.data?.verses ?? []
  const selected = passage.selected_verses

  /** Đổi địa chỉ thì phải tải lại. */
  const retarget = (patch: Partial<PassageDraft>) =>
    onChange({
      ...patch,
      loaded: false,
      selected_verses: [],
      label: null,
      confirmed_long: false,
      pending: null,
      source_input: null,
    })

  const load = async () => {
    const { data } = await chapter.refetch()
    if (!data) return
    const last = data.verses.at(-1)?.verse ?? 1
    const from = passage.v_from ?? 1
    const to = passage.v_to ?? passage.v_from ?? last
    const wanted = new Set(range(from, to))
    onChange({
      loaded: true,
      selected_verses: data.verses.map((v) => v.verse).filter((n) => wanted.has(n)),
    })
    setExpanded(true)
  }

  // Nhãn tạm trong lúc chờ xem trước.
  const wholeChapter = !selected.length || (verses.length > 0 && selected.length === verses.length)
  const autoLabel = book
    ? `${book.name} ${passage.chapter}${wholeChapter ? '' : `:${formatRanges(selected)}`}`
    : ''

  const verseInput = (key: 'v_from' | 'v_to') => (
    <input
      type="number"
      min={1}
      className="field"
      placeholder={key === 'v_from' ? 'Tất cả' : ''}
      value={passage[key] ?? ''}
      onChange={(e) => retarget({ [key]: Number(e.target.value) || null })}
    />
  )

  return (
    <div className="space-y-2">
      {passage.pending && (
        <Notice tone="warning">
          “{passage.pending.input}” — ý bạn là?
          <div className="mt-1.5 flex flex-wrap gap-2">
            {passage.pending.suggestions.map((s) => (
              <Button
                key={s.book_idx}
                size="sm"
                onClick={() => onChange({ book_idx: s.book_idx, pending: null })}
              >
                {s.name} {passage.chapter}
              </Button>
            ))}
          </div>
        </Notice>
      )}
      <div className="grid grid-cols-3 items-end gap-2 sm:grid-cols-[2fr_1fr_1fr_1fr_auto]">
        <div className="col-span-3 sm:col-span-1">
          <Field label="Sách">
            <BookSelect
              books={books}
              value={passage.pending ? null : passage.book_idx}
              onChange={(book_idx) => retarget({ book_idx })}
            />
          </Field>
        </div>
        <Field label="Chương">
          <select
            className="field"
            value={passage.chapter}
            onChange={(e) => retarget({ chapter: Number(e.target.value) })}
          >
            {range(1, book?.chapters ?? passage.chapter).map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </Field>
        <Field label="Từ câu">{verseInput('v_from')}</Field>
        <Field label="Đến câu">{verseInput('v_to')}</Field>
        <div className="col-span-3 flex justify-end gap-1.5 sm:col-span-1">
          <Button
            variant={passage.loaded ? 'secondary' : 'primary'}
            icon={Download}
            disabled={!!passage.pending}
            busy={chapter.isFetching}
            onClick={() => void load()}
          >
            Tải câu
          </Button>
          <IconButton label="Xóa đoạn" icon={Trash2} variant="danger" onClick={onRemove} />
        </div>
      </div>
      {chapter.isFetching && <Spinner label="Đang tra Kinh Thánh…" />}
      <ErrorNotice error={chapter.error} />
      {passage.loaded && (
        <div className="flex flex-wrap items-center gap-2">
          {sermon ? (
            <input
              className="field max-w-60"
              aria-label="Nhãn ô tham chiếu"
              title="Chữ hiện trong khung địa chỉ trên slide"
              value={passage.label ?? computedLabel ?? autoLabel}
              onChange={(e) => onChange({ label: e.target.value })}
            />
          ) : (
            <span className="text-sm font-medium">{computedLabel ?? autoLabel}</span>
          )}
          {sermon && passage.label !== null && (
            <IconButton
              label="Dùng nhãn tự động"
              icon={RotateCcw}
              onClick={() => onChange({ label: null })}
            />
          )}
          <span className="flex-1" />
          <Badge tone="accent">{selected.length} slide</Badge>
          <IconButton
            label={expanded ? 'Ẩn câu' : 'Hiện câu'}
            icon={expanded ? ChevronUp : ChevronDown}
            size="sm"
            aria-expanded={expanded}
            onClick={() => setExpanded(!expanded)}
          />
        </div>
      )}
      {sermon && passage.loaded && (needsConfirmation || selected.length > LONG_PASSAGE) && (
        <Notice tone="warning">
          <Switch
            label={`Đoạn dài: lấy đủ ${selected.length} slide`}
            hint="Bật để xác nhận, hoặc bỏ chọn bớt câu bên dưới."
            checked={passage.confirmed_long}
            onChange={(confirmed_long) => onChange({ confirmed_long })}
          />
        </Notice>
      )}
      {passage.loaded && expanded && verses.length > 0 && (
        <VerseChecklist
          items={verses.map((v) => ({ id: v.verse, number: v.verse, text: v.text }))}
          selected={selected}
          onChange={(selected_verses) => onChange({ selected_verses, confirmed_long: false })}
        />
      )}
    </div>
  )
}
