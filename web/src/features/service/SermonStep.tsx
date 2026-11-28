/** Bước 4: các đoạn Kinh Thánh cho bài giảng. */
import { Badge, Card } from '../../components/ui'
import type { Preview } from '../../lib/types'
import type { PassageDraft } from './draft'
import { PassageList } from './PassageList'
import type { UpdateDraft } from './useDraft'

export function SermonStep({
  passages,
  preview,
  update,
}: {
  passages: PassageDraft[]
  preview: Preview | undefined
  update: UpdateDraft
}) {
  return (
    <Card
      step={4}
      title="Bài giảng"
      hint="Câu gốc và các đoạn Kinh Thánh. Mỗi câu là một slide."
      badge={passages.length > 0 && <Badge>{passages.length} đoạn</Badge>}
    >
      <PassageList
        sermon
        passages={passages}
        preview={preview}
        onChange={(change) => update((draft) => ({ part3: change(draft.part3) }))}
      />
    </Card>
  )
}
