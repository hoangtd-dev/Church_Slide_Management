/** Thêm / sửa bài hát với xem trước trực tiếp: lời đã làm sạch, slide và cảnh báo. */
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { ArrowLeft, Check, GalleryHorizontalEnd, Sparkle } from 'lucide-react'
import { useState } from 'react'
import { IssueList } from '../../components/IssueList'
import { SlideThumbnail } from '../../components/SlidePreview'
import {
  Badge,
  Button,
  Card,
  Disclosure,
  EmptyState,
  ErrorNotice,
  Field,
  IconButton,
  InfoTip,
  Spinner,
  Switch,
} from '../../components/ui'
import { api } from '../../lib/api'
import { useDebounced } from '../../lib/hooks'
import type { Song } from '../../lib/types'
import { useSongMutations } from './api'
import { sectionsToText, textToSections } from './lyricsFormat'

const SECTION_NAMES = { V: 'Khổ', DK: 'Điệp khúc', BR: 'Bridge' }

export function SongEditor({ song, onClose }: { song: Song | null; onClose: () => void }) {
  const [title, setTitle] = useState(song?.title ?? '')
  const [author, setAuthor] = useState(song?.author ?? '')
  const [raw, setRaw] = useState(song?.raw_lyrics ?? '')
  /** null = tự động từ bản gốc; chuỗi = bản sửa tay đang khóa ghi đè. */
  const [manual, setManual] = useState<string | null>(
    song?.manual_override && song.parsed ? sectionsToText(song.parsed.sections) : null,
  )
  const { save } = useSongMutations()

  const input = useDebounced(
    JSON.stringify({
      raw,
      parsed: manual === null ? null : { sections: textToSections(manual), warnings: [] },
    }),
    400,
  )
  const preview = useQuery({
    queryKey: ['song-preview', input],
    queryFn: ({ signal }) => {
      const body = JSON.parse(input)
      return api.songs.parse(body.raw, body.parsed, signal)
    },
    placeholderData: keepPreviousData,
    retry: false,
  })
  const data = preview.data

  const submit = async () => {
    await save.mutateAsync({
      id: song?.id,
      title: title.trim(),
      author: author.trim() || null,
      raw_lyrics: raw,
      manual_sections: manual === null ? null : textToSections(manual),
    })
    onClose()
  }

  return (
    <div className="animate-enter space-y-4">
      <div className="flex items-center gap-2">
        <IconButton label="Quay lại (không lưu)" icon={ArrowLeft} onClick={onClose} />
        <h1 className="flex-1 truncate text-2xl font-semibold tracking-tight">
          {song ? 'Sửa bài hát' : 'Bài hát mới'}
        </h1>
        <Button
          variant="primary"
          icon={Check}
          disabled={!title.trim()}
          busy={save.isPending}
          onClick={() => void submit().catch(() => undefined)}
        >
          Lưu
        </Button>
      </div>
      <ErrorNotice error={save.error} />
      <div className="grid items-start gap-4 lg:grid-cols-2">
        <Card>
          <div className="space-y-3">
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Tên bài">
                <input
                  className="field"
                  autoFocus={!song}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                />
              </Field>
              <Field label="Tác giả">
                <input
                  className="field"
                  placeholder="Tùy chọn"
                  value={author}
                  onChange={(e) => setAuthor(e.target.value)}
                />
              </Field>
            </div>
            <Field label="Lời bài hát" hint="Dán nguyên bản. Hợp âm và nhãn đoạn được xử lý tự động.">
              <textarea
                className="field h-[28rem] font-mono leading-relaxed"
                placeholder={'1. Dòng thứ nhất…\n\nĐiệp khúc:\n…'}
                value={raw}
                onChange={(e) => setRaw(e.target.value)}
              />
            </Field>
          </div>
        </Card>
        <div className="min-w-0 space-y-4">
          <Card
            icon={Sparkle}
            title="Lời đã làm sạch"
            actions={
              <>
                {preview.isFetching && <Spinner label="" />}
                <Switch
                  label="Sửa tay"
                  hint="Khóa bản sửa tay: không phân tích lại từ bản gốc."
                  checked={manual !== null}
                  disabled={!data}
                  onChange={(on) =>
                    setManual(on ? sectionsToText(data?.parsed.sections ?? []) : null)
                  }
                />
              </>
            }
          >
            <ErrorNotice error={preview.error} />
            {manual !== null ? (
              <div className="space-y-1.5">
                <div className="flex items-center gap-1 text-xs text-muted">
                  Cú pháp
                  <InfoTip text={'Dòng “## V”, “## DK”, “## BR” bắt đầu một đoạn.\nThêm “x2” để lặp đoạn.'} />
                </div>
                <textarea
                  className="field h-72 font-mono"
                  aria-label="Lời sửa tay"
                  value={manual}
                  onChange={(e) => setManual(e.target.value)}
                />
              </div>
            ) : (
              <div className="max-h-72 space-y-3 overflow-y-auto text-sm">
                {data?.parsed.sections.map((section, i) => (
                  <div key={i} className="space-y-1">
                    <Badge tone={section.type === 'DK' ? 'accent' : 'neutral'}>
                      {SECTION_NAMES[section.type]}
                      {section.repeat > 1 && ` ×${section.repeat}`}
                    </Badge>
                    {section.lines.map((line, j) => (
                      <p key={j}>{line}</p>
                    ))}
                  </div>
                ))}
                {data && !data.parsed.sections.length && (
                  <p className="text-faint">Chưa có lời.</p>
                )}
              </div>
            )}
            {!!data?.parsed.warnings.length && (
              <div className="mt-3">
                <Disclosure title="Nghi lỗi chính tả" tone="warning" count={data.parsed.warnings.length}>
                  <ul className="list-disc space-y-1 pl-5 text-muted">
                    {data.parsed.warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </Disclosure>
              </div>
            )}
          </Card>
          <Card
            icon={GalleryHorizontalEnd}
            title="Slide"
            badge={<Badge>{data?.slides.length ?? 0}</Badge>}
          >
            <div className="space-y-3">
              {data && <IssueList issues={data.issues} />}
              {data?.render ? (
                <div className="grid grid-cols-2 gap-3">
                  {data.slides.map((slide) => (
                    <SlideThumbnail key={slide.key} slide={slide} render={data.render!} />
                  ))}
                </div>
              ) : (
                <EmptyState icon={GalleryHorizontalEnd} title="Cần template để xem trước" />
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
