import { Upload } from 'lucide-react'
import { useState } from 'react'
import { Badge, Button, ErrorNotice, Modal } from '../../components/ui'
import { useSongMutations } from './api'
import { splitBulkImport } from './lyricsFormat'

const EXAMPLE = '=== Tên bài thứ nhất ===\nLời…\n\n=== Tên bài thứ hai ===\nLời…'

export function BulkImport({ onClose }: { onClose: () => void }) {
  const [text, setText] = useState('')
  const songs = splitBulkImport(text)
  const { importMany } = useSongMutations()
  const run = () =>
    importMany.mutate(
      songs.map((song) => ({ ...song, author: null, manual_sections: null, approve: false })),
      { onSuccess: onClose },
    )

  return (
    <Modal title="Nhập hàng loạt" onClose={onClose}>
      <div className="space-y-3">
        <textarea
          className="field h-80 font-mono"
          aria-label="Nội dung nhập"
          placeholder={EXAMPLE}
          autoFocus
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        {songs.length > 0 && (
          <ul className="flex flex-wrap gap-2">
            {songs.map((song, i) => (
              <li key={i}>
                <Badge
                  tone={song.raw_lyrics ? 'accent' : 'error'}
                  hint={song.raw_lyrics ? undefined : 'Chưa có lời'}
                >
                  {song.title}
                </Badge>
              </li>
            ))}
          </ul>
        )}
        <ErrorNotice error={importMany.error} />
        <div className="flex justify-end">
          <Button
            variant="primary"
            icon={Upload}
            disabled={!songs.length}
            busy={importMany.isPending}
            onClick={run}
          >
            Nhập {songs.length} bài
          </Button>
        </div>
      </div>
    </Modal>
  )
}
