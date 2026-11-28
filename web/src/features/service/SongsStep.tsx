import { Eye, Music, Plus, Search, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { SlideThumbnail } from '../../components/SlidePreview'
import { SortableList } from '../../components/SortableList'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorNotice,
  IconButton,
  IconInput,
  Modal,
  Notice,
  Segmented,
  Switch,
} from '../../components/ui'
import { useSongs } from '../../lib/queries'
import { hasLyrics, needsReview } from '../../lib/song'
import { searchKey } from '../../lib/text'
import type { Preview, Song, SongChoice } from '../../lib/types'
import type { UpdateDraft } from './useDraft'

const MAX_SUGGESTIONS = 8

function SongPicker({
  songs,
  chosen,
  onPick,
}: {
  songs: Song[]
  chosen: Set<string>
  onPick: (song: Song) => void
}) {
  const [query, setQuery] = useState('')
  const key = searchKey(query)
  const matches = songs
    .filter((s) => !chosen.has(s.id) && searchKey(s.title).includes(key))
    .slice(0, MAX_SUGGESTIONS)

  return (
    <div className="mb-3 space-y-2.5">
      <IconInput
        icon={Search}
        aria-label="Tìm bài hát"
        placeholder="Tìm bài hát…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      <div className="flex flex-wrap items-center gap-2">
        {matches.map((song) => (
          <Button
            key={song.id}
            size="sm"
            icon={Plus}
            className="!rounded-full"
            onClick={() => {
              onPick(song)
              setQuery('')
            }}
          >
            {song.title}
            {!hasLyrics(song) && <span className="text-danger">· chưa có lời</span>}
            {needsReview(song) && <span className="text-warning">· chờ duyệt</span>}
          </Button>
        ))}
        {!!query && !matches.length && (
          <Link to="/songs" className="text-sm text-accent-fg hover:underline">
            Không tìm thấy · Thêm bài mới
          </Link>
        )}
      </div>
    </div>
  )
}

export function SongsStep({
  choices,
  preview,
  update,
}: {
  choices: SongChoice[]
  preview: Preview | undefined
  update: UpdateDraft
}) {
  const songs = useSongs()
  const [previewing, setPreviewing] = useState<string | null>(null)
  const byId = new Map(songs.data?.map((s) => [s.id, s]))
  const patch = (id: string, values: Partial<SongChoice>) =>
    update({ songs: choices.map((c) => (c.song_id === id ? { ...c, ...values } : c)) })
  const slidesOf = (id: string) =>
    preview?.slides.filter((s) => s.key.startsWith(`p1.${id}#`)) ?? []

  return (
    <Card step={2} title="Bài hát" badge={<Badge>{choices.length} bài</Badge>}>
      <ErrorNotice error={songs.error} />
      <SongPicker
        songs={songs.data ?? []}
        chosen={new Set(choices.map((c) => c.song_id))}
        onPick={(song) =>
          update({
            songs: [
              ...choices,
              { song_id: song.id, title_mode: 'song_n', repeat_x2: true, skip_lyrics: false },
            ],
          })
        }
      />
      {!choices.length && (
        <EmptyState
          icon={Music}
          title={songs.data?.length === 0 ? 'Thư viện đang trống' : 'Chưa chọn bài nào'}
          action={
            songs.data?.length === 0 && (
              <Link to="/songs" className="text-sm font-medium text-accent-fg hover:underline">
                Thêm bài hát
              </Link>
            )
          }
        />
      )}
      <SortableList
        items={choices}
        getId={(c) => c.song_id}
        onReorder={(ordered) => update({ songs: ordered })}
      >
        {(choice, index) => {
          const song = byId.get(choice.song_id)
          const missing = song ? !hasLyrics(song) : false
          const unreviewed = song ? needsReview(song) && !choice.skip_lyrics : false
          const hasRepeat = !!song?.parsed.sections.some((s) => s.repeat > 1)
          return (
            <div className="space-y-2.5">
              <div className="flex items-center gap-2">
                <span className="flex size-6 shrink-0 items-center justify-center rounded-md bg-hover text-xs text-muted">
                  {index + 1}
                </span>
                <span className="min-w-0 flex-1 truncate font-medium">
                  {song?.title ?? <span className="text-danger">Bài đã bị xóa</span>}
                </span>
                <span className="hidden sm:inline-flex">
                  <Badge>{slidesOf(choice.song_id).length} slide</Badge>
                </span>
                <IconButton
                  label="Xem slide"
                  icon={Eye}
                  size="sm"
                  disabled={!slidesOf(choice.song_id).length}
                  onClick={() => setPreviewing(choice.song_id)}
                />
                <IconButton
                  label="Bỏ bài này"
                  icon={X}
                  variant="danger"
                  size="sm"
                  onClick={() =>
                    update({ songs: choices.filter((c) => c.song_id !== choice.song_id) })
                  }
                />
              </div>
              <div className="flex flex-wrap items-center gap-4">
                <Segmented
                  label="Chữ trên slide tiêu đề"
                  size="sm"
                  value={choice.title_mode}
                  onChange={(title_mode) => patch(choice.song_id, { title_mode })}
                  options={[
                    { value: 'song_n', label: `Song ${index + 1}`, hint: 'Slide tiêu đề đánh số' },
                    { value: 'name', label: 'Tên bài', hint: 'Slide tiêu đề ghi tên bài hát' },
                  ]}
                />
                {hasRepeat && (
                  <Switch
                    label="Lặp x2"
                    hint="Nhân đôi đoạn lời có đánh dấu (x2)."
                    checked={choice.repeat_x2}
                    onChange={(repeat_x2) => patch(choice.song_id, { repeat_x2 })}
                  />
                )}
              </div>
              {unreviewed && (
                <Notice tone="warning">
                  Lời chưa được duyệt ·{' '}
                  <Link to="/songs" className="font-medium text-accent-fg underline">
                    Duyệt lời
                  </Link>
                </Notice>
              )}
              {missing && (
                <Notice tone="error">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span>
                      Chưa có lời ·{' '}
                      <Link to="/songs" className="font-medium text-accent-fg underline">
                        Thêm lời
                      </Link>
                    </span>
                    <Switch
                      label="Chỉ tạo tiêu đề"
                      hint="Bỏ qua lời, chỉ tạo slide tiêu đề cho bài này."
                      checked={choice.skip_lyrics}
                      onChange={(skip_lyrics) => patch(choice.song_id, { skip_lyrics })}
                    />
                  </div>
                </Notice>
              )}
            </div>
          )
        }}
      </SortableList>
      {previewing && preview && (
        <Modal
          title={byId.get(previewing)?.title ?? 'Slide'}
          onClose={() => setPreviewing(null)}
        >
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
            {slidesOf(previewing).map((slide) => (
              <SlideThumbnail key={slide.key} slide={slide} render={preview.render} />
            ))}
          </div>
        </Modal>
      )}
    </Card>
  )
}
