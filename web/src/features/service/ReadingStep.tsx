/** Bước 3: Kinh Thánh đối đáp - nhiều đoạn Kinh Thánh, hoặc dán văn bản. */
import { BookOpen, ClipboardPaste } from 'lucide-react'
import { VerseChecklist } from '../../components/VerseChecklist'
import { Badge, Card, Disclosure, Segmented } from '../../components/ui'
import type { Preview } from '../../lib/types'
import type { ReadingDraft } from './draft'
import { PassageList } from './PassageList'
import type { UpdateDraft } from './useDraft'

function FromPaste({
  value,
  preview,
  onChange,
}: {
  value: ReadingDraft
  preview: Preview | undefined
  onChange: (patch: Partial<ReadingDraft>) => void
}) {
  const lines = value.pasted.split('\n').filter((line) => line.trim())
  const kept = lines.map((_, i) => i).filter((i) => !value.excluded.includes(i))
  const table = preview?.tables.find((t) => t.part === 2)

  return (
    <div className="space-y-3">
      <textarea
        className="field h-40"
        aria-label="Văn bản đối đáp"
        placeholder="Mỗi câu một dòng…"
        value={value.pasted}
        onChange={(e) => onChange({ pasted: e.target.value, excluded: [] })}
      />
      {lines.length > 0 && (
        <VerseChecklist
          items={lines.map((text, id) => ({ id, number: null, text }))}
          selected={kept}
          onChange={(selected) =>
            onChange({ excluded: lines.map((_, i) => i).filter((i) => !selected.includes(i)) })
          }
        />
      )}
      {table && (
        <Disclosure title="Xem trước" count={table.verses.length}>
          <ul className="space-y-1">
            {table.verses.map((v, i) => (
              // Giống slide: không ghi số câu, câu lẻ chữ thẳng, câu chẵn chữ nghiêng.
              <li key={i} className={i % 2 ? 'italic' : undefined}>
                {v.text}
              </li>
            ))}
          </ul>
        </Disclosure>
      )}
    </div>
  )
}

export function ReadingStep({
  value,
  preview,
  update,
}: {
  value: ReadingDraft
  preview: Preview | undefined
  update: UpdateDraft
}) {
  const patch = (values: Partial<ReadingDraft>) =>
    update((draft) => ({ part2: { ...draft.part2, ...values } }))

  return (
    <Card
      step={3}
      title="Kinh Thánh đối đáp"
      hint={'Chọn được nhiều đoạn; slide theo đúng thứ tự trong danh sách.\nSlide không ghi số câu; chữ thẳng và nghiêng xen kẽ.'}
      badge={
        value.mode === 'bible' &&
        value.passages.length > 0 && <Badge>{value.passages.length} đoạn</Badge>
      }
      actions={
        <Segmented
          label="Nguồn văn bản"
          size="sm"
          value={value.mode}
          onChange={(mode) => patch({ mode })}
          options={[
            { value: 'bible', label: 'Kinh Thánh', icon: BookOpen },
            { value: 'paste', label: 'Dán', icon: ClipboardPaste, hint: 'Dán văn bản có sẵn' },
          ]}
        />
      }
    >
      {value.mode === 'bible' ? (
        <PassageList
          passages={value.passages}
          preview={preview}
          onChange={(change) =>
            update((draft) => ({
              part2: { ...draft.part2, passages: change(draft.part2.passages) },
            }))
          }
        />
      ) : (
        <FromPaste value={value} preview={preview} onChange={patch} />
      )}
    </Card>
  )
}
