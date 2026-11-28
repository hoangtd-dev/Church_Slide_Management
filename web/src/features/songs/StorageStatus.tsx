/** Sức chứa của file bài hát: cảnh báo khi sắp hoặc đã vượt giới hạn. */
import { cx, Notice, Tooltip } from '../../components/ui'
import { useSongStorage } from '../../lib/queries'
import type { StorageStatus } from '../../lib/types'

/** Hiện ở mọi trang; không có gì khi còn thoải mái. */
export function StorageWarning() {
  const storage = useSongStorage()
  if (!storage || storage.level === 'ok') return null
  return (
    <div className="mb-4" role="alert">
      <Notice tone={storage.level === 'exceeded' ? 'error' : 'warning'}>{storage.message}</Notice>
    </div>
  )
}

const LEVEL_COLORS: Record<StorageStatus['level'], string> = {
  ok: 'bg-accent',
  warning: 'bg-warning',
  exceeded: 'bg-danger',
}

/** Thanh nhỏ cho biết đã dùng bao nhiêu sức chứa; số chi tiết nằm trong tooltip. */
export function StorageMeter({ storage }: { storage: StorageStatus }) {
  const { songs, size_bytes, limits, level } = storage
  const used = Math.min(1, Math.max(songs / limits.max_songs, size_bytes / limits.max_bytes))
  const kilobytes = (bytes: number) => Math.ceil(bytes / 1024).toLocaleString('vi')
  const detail = `${songs}/${limits.max_songs} bài\n${kilobytes(size_bytes)}/${kilobytes(limits.max_bytes)} KB`

  return (
    <Tooltip content={detail}>
      <span
        tabIndex={0}
        role="meter"
        aria-label="Sức chứa thư viện"
        aria-valuenow={Math.round(used * 100)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuetext={detail}
        className="flex items-center gap-2 rounded-full bg-panel py-1.5 pr-3 pl-2 text-xs text-muted"
      >
        <span className="h-1.5 w-16 overflow-hidden rounded-full bg-line">
          <span
            className={cx('block h-full rounded-full', LEVEL_COLORS[level])}
            style={{ width: `${Math.max(used * 100, songs ? 4 : 0)}%` }}
          />
        </span>
        {songs} bài
      </span>
    </Tooltip>
  )
}
