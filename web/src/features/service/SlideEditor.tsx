/** Chỉnh tay một slide: sửa chữ, cỡ chữ, gộp / tách (chỉ với slide lời). */
import { Check, Merge, Scissors, Undo2 } from 'lucide-react'
import { useState } from 'react'
import { SlidePreview } from '../../components/SlidePreview'
import { Button, Field, IconButton, Modal, Notice } from '../../components/ui'
import type { RenderContext, SlideOverride, SlideSpec } from '../../lib/types'

export function SlideEditor({
  slide,
  render,
  override,
  onSave,
  onClose,
}: {
  slide: SlideSpec
  render: RenderContext
  override: SlideOverride | undefined
  onSave: (override: SlideOverride | null) => void
  onClose: () => void
}) {
  const original = slide.paragraphs.map((p) => p.text).join('\n')
  const [text, setText] = useState(original)
  const [size, setSize] = useState(override?.size ?? 0)
  const isLyrics = slide.kind === 'song_lyrics'
  const editable = slide.paragraphs.length > 0 && slide.kind !== 'cover'

  const save = (values: SlideOverride) => {
    onSave({ ...override, ...values })
    onClose()
  }

  return (
    <Modal title={`Slide ${slide.number}`} onClose={onClose}>
      <div className="grid gap-4 md:grid-cols-2">
        <div className="space-y-2">
          <SlidePreview slide={slide} render={render} />
          {slide.warnings.map((w) => (
            <Notice key={w} tone="error">
              {w}
            </Notice>
          ))}
        </div>
        {!editable ? (
          <p className="self-center text-center text-sm text-muted">
            Slide giữ nguyên theo mẫu.
          </p>
        ) : (
          <div className="space-y-3">
            <Field label="Chữ" hint={isLyrics ? 'Mỗi dòng là một câu.' : undefined}>
              <textarea
                className="field h-40"
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
            </Field>
            <Field label="Cỡ chữ">
              <select
                className="field"
                value={size}
                onChange={(e) => setSize(Number(e.target.value))}
              >
                <option value={0}>Tự động</option>
                {[44, 42, 40, 36, 32, 30, 28].map((n) => (
                  <option key={n} value={n}>
                    {n}pt
                  </option>
                ))}
              </select>
            </Field>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="primary"
                icon={Check}
                disabled={!text.trim()}
                onClick={() =>
                  save({
                    texts:
                      text !== original
                        ? text.split('\n').filter((line) => line.trim())
                        : override?.texts,
                    size: size || null,
                  })
                }
              >
                Lưu
              </Button>
              {isLyrics && (
                <IconButton
                  variant="secondary"
                  label="Gộp với slide sau"
                  hint="Gộp với slide sau (chỉ trong cùng một khổ hoặc điệp khúc)."
                  icon={Merge}
                  onClick={() =>
                    save({ merge_next: (override?.merge_next ?? 0) + 1, texts: null })
                  }
                />
              )}
              {override && (
                <IconButton
                  variant="danger"
                  label="Khôi phục tự động"
                  icon={Undo2}
                  onClick={() => {
                    onSave(null)
                    onClose()
                  }}
                />
              )}
            </div>
            {isLyrics && !override?.merge_next && slide.paragraphs.length > 1 && (
              <div className="space-y-1.5">
                <p className="text-xs font-medium text-muted">Tách trước câu</p>
                {slide.paragraphs.slice(1).map((p, i) => (
                  <Button
                    key={i}
                    size="sm"
                    icon={Scissors}
                    className="w-full !justify-start !whitespace-normal !h-auto py-2 text-left"
                    onClick={() => save({ split_at: i + 1, texts: null })}
                  >
                    {p.text}
                  </Button>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </Modal>
  )
}
