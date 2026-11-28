import { GalleryHorizontalEnd, Undo2 } from 'lucide-react'
import { useState } from 'react'
import { SlideThumbnail } from '../../components/SlidePreview'
import { Button, Card, Segmented } from '../../components/ui'
import type { Preview, SlideOverride } from '../../lib/types'
import { SlideEditor } from './SlideEditor'
import type { UpdateDraft } from './useDraft'

const FILTERS = [
  { value: 'all', label: 'Tất cả', part: null },
  { value: 'songs', label: 'Bài hát', part: 1 },
  { value: 'reading', label: 'Đối đáp', part: 2 },
  { value: 'sermon', label: 'Bài giảng', part: 3 },
] as const

type Filter = (typeof FILTERS)[number]['value']

export function SlidesPanel({
  preview,
  overrides,
  update,
}: {
  preview: Preview
  overrides: Record<string, SlideOverride>
  update: UpdateDraft
}) {
  const [editing, setEditing] = useState<string | null>(null)
  const [filter, setFilter] = useState<Filter>('all')
  const slide = preview.slides.find((s) => s.key === editing)
  const edits = Object.keys(overrides).length
  const part = FILTERS.find((f) => f.value === filter)!.part
  const shown = preview.slides.filter((s) => part === null || s.part === part)

  const save = (key: string, override: SlideOverride | null) =>
    update((draft) => {
      const next = { ...draft.overrides }
      if (override) next[key] = override
      else delete next[key]
      return { overrides: next }
    })

  return (
    <Card
      icon={GalleryHorizontalEnd}
      title="Xem trước"
      hint="Bấm vào slide để sửa chữ, đổi cỡ, gộp hoặc tách."
      actions={
        edits > 0 && (
          <Button
            variant="danger"
            size="sm"
            icon={Undo2}
            onClick={() => update({ overrides: {} })}
          >
            Bỏ {edits} chỉnh sửa
          </Button>
        )
      }
    >
      <div className="mb-3">
        <Segmented
          label="Lọc theo phần"
          size="sm"
          value={filter}
          onChange={setFilter}
          options={FILTERS.map(({ value, label }) => ({ value, label }))}
        />
      </div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-4">
        {shown.map((s) => (
          <SlideThumbnail
            key={s.key}
            slide={s}
            render={preview.render}
            onClick={() => setEditing(s.key)}
          />
        ))}
      </div>
      {!shown.length && <p className="text-sm text-faint">Chưa có slide ở phần này.</p>}
      {slide && (
        <SlideEditor
          slide={slide}
          render={preview.render}
          override={overrides[slide.key]}
          onSave={(override) => save(slide.key, override)}
          onClose={() => setEditing(null)}
        />
      )}
    </Card>
  )
}
