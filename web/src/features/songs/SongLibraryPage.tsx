import { Music, Pencil, Plus, Search, Trash2, Upload } from 'lucide-react'
import { useState } from 'react'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorNotice,
  IconButton,
  IconInput,
  PageHeader,
  Segmented,
  Spinner,
  useConfirm,
} from '../../components/ui'
import { useSongs, useSongStorage } from '../../lib/queries'
import { hasLyrics, needsReview } from '../../lib/song'
import { searchKey } from '../../lib/text'
import type { Song } from '../../lib/types'
import { useSongMutations } from './api'
import { BulkImport } from './BulkImport'
import { SongEditor } from './SongEditor'
import { StorageMeter } from './StorageStatus'

const SORTS = {
  name: { label: 'Theo tên', compare: (a: Song, b: Song) => a.title.localeCompare(b.title, 'vi') },
  newest: {
    label: 'Mới thêm',
    compare: (a: Song, b: Song) => b.created_at.localeCompare(a.created_at),
  },
}

const FILTERS = {
  all: { label: 'Tất cả', test: (_: Song) => true },
  pending: { label: 'Chờ duyệt', test: needsReview },
  missing: { label: 'Chưa có lời', test: (s: Song) => !hasLyrics(s) },
  warnings: { label: 'Cảnh báo', test: (s: Song) => s.parsed.warnings.length > 0 },
  manual: { label: 'Sửa tay', test: (s: Song) => s.manual_override },
}

type Filter = keyof typeof FILTERS

function SongRow({
  song,
  onEdit,
  onDelete,
}: {
  song: Song
  onEdit: () => void
  onDelete: () => void
}) {
  const warnings = song.parsed.warnings

  return (
    <li className="flex items-center gap-3 rounded-xl border border-transparent px-2 py-2 transition hover:border-line hover:bg-raised/60">
      <button type="button" onClick={onEdit} className="flex min-w-0 flex-1 items-center gap-3 text-left">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent/15 text-accent-fg">
          <Music className="size-4" aria-hidden />
        </span>
        <span className="min-w-0">
          <span className="block truncate text-sm font-medium">{song.title}</span>
          {song.author && <span className="block truncate text-xs text-faint">{song.author}</span>}
        </span>
      </button>
      {!hasLyrics(song) && <Badge tone="error">Chưa có lời</Badge>}
      {needsReview(song) && (
        <Badge tone="warning" hint="Mở bài, kiểm tra lời rồi bấm duyệt.">
          Chờ duyệt
        </Badge>
      )}
      <div className="hidden items-center gap-1.5 sm:flex">
        {warnings.length > 0 && (
          <Badge tone="warning" hint={warnings.join('\n')}>
            {warnings.length} cảnh báo
          </Badge>
        )}
        {song.manual_override && (
          <Badge tone="info" hint="Lời đã sửa tay, không phân tích lại từ bản gốc.">
            Sửa tay
          </Badge>
        )}
      </div>
      <div className="flex">
        <IconButton label={`Sửa ${song.title}`} hint="Sửa" icon={Pencil} onClick={onEdit} />
        <IconButton
          label={`Xóa ${song.title}`}
          hint="Xóa"
          icon={Trash2}
          variant="danger"
          onClick={onDelete}
        />
      </div>
    </li>
  )
}

export function SongLibraryPage() {
  const songs = useSongs()
  const storage = useSongStorage()
  const { remove } = useSongMutations()
  const [confirm, confirmDialog] = useConfirm()
  const [query, setQuery] = useState('')
  const [sort, setSort] = useState<keyof typeof SORTS>('name')
  const [filter, setFilter] = useState<Filter>('all')
  const [editing, setEditing] = useState<Song | 'new' | null>(null)
  const [importing, setImporting] = useState(false)

  if (editing)
    return (
      <SongEditor song={editing === 'new' ? null : editing} onClose={() => setEditing(null)} />
    )

  const all = songs.data ?? []
  const key = searchKey(query)
  const visible = all
    .filter((s) => searchKey(`${s.title} ${s.author ?? ''}`).includes(key))
    .filter(FILTERS[filter].test)
    .sort(SORTS[sort].compare)
  const addButton = (
    <Button variant="primary" icon={Plus} onClick={() => setEditing('new')}>
      Thêm bài
    </Button>
  )

  return (
    <div className="space-y-4">
      <PageHeader
        title="Bài hát"
        badge={storage && <StorageMeter storage={storage} />}
        actions={
          <>
            <IconButton
              variant="secondary"
              label="Nhập hàng loạt"
              icon={Upload}
              onClick={() => setImporting(true)}
            />
            {addButton}
          </>
        }
      />
      <ErrorNotice error={songs.error ?? remove.error} />
      <Card>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <IconInput
            icon={Search}
            className="min-w-48 flex-1"
            aria-label="Tìm bài hát"
            placeholder="Tìm bài hát…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <Segmented
            label="Lọc"
            value={filter}
            onChange={setFilter}
            options={(Object.keys(FILTERS) as Filter[]).map((value) => ({
              value,
              label: FILTERS[value].label,
              count: value === 'all' ? undefined : all.filter(FILTERS[value].test).length,
            }))}
          />
          <select
            className="field !w-auto"
            aria-label="Sắp xếp"
            value={sort}
            onChange={(e) => setSort(e.target.value as keyof typeof SORTS)}
          >
            {Object.entries(SORTS).map(([value, s]) => (
              <option key={value} value={value}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
        {songs.isPending && <Spinner />}
        <ul className="space-y-1">
          {visible.map((song) => (
            <SongRow
              key={song.id}
              song={song}
              onEdit={() => setEditing(song)}
              onDelete={() =>
                confirm({
                  title: 'Xóa bài hát?',
                  message: `“${song.title}” sẽ bị xóa khỏi thư viện.`,
                  action: 'Xóa',
                  onConfirm: () => remove.mutate(song.id),
                })
              }
            />
          ))}
        </ul>
        {songs.data && !visible.length && (
          <EmptyState
            icon={Music}
            title={all.length ? 'Không có bài phù hợp' : 'Thư viện đang trống'}
            action={!all.length && addButton}
          />
        )}
      </Card>
      {confirmDialog}
      {importing && <BulkImport onClose={() => setImporting(false)} />}
    </div>
  )
}
