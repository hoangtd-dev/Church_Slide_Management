/** Danh sách đoạn Kinh Thánh (Phần 2 và Phần 3): nhập nhanh, sắp xếp, chọn câu. */
import { useMutation } from '@tanstack/react-query'
import { CornerDownLeft, Plus, Zap } from 'lucide-react'
import { useState } from 'react'
import { SortableList } from '../../components/SortableList'
import { Button, ErrorNotice, IconButton, IconInput, Notice } from '../../components/ui'
import { api } from '../../lib/api'
import { useBooks } from '../../lib/queries'
import type { ParsedReference, Preview } from '../../lib/types'
import { newPassage, type PassageDraft } from './draft'
import { PassageRow } from './PassageRow'

function toDraft(reference: ParsedReference): PassageDraft | null {
  const suggestions = reference.suggestions
  const bookIdx = reference.book_idx ?? suggestions[0]?.book_idx
  if (bookIdx === undefined || reference.chapter === null) return null
  const verses = reference.verses
  const contiguous = verses.every((v, i) => i === 0 || v === verses[i - 1] + 1)
  return newPassage({
    book_idx: bookIdx,
    chapter: reference.chapter,
    source_input: reference.input,
    v_from: verses[0] ?? null,
    v_to: contiguous ? (verses.at(-1) ?? null) : null,
    // Danh sách rời rạc: tải sẵn đúng các câu đã gõ.
    ...(verses.length && !contiguous ? { selected_verses: verses, loaded: true } : {}),
    pending: reference.needs_confirmation
      ? {
          input: reference.input,
          suggestions: suggestions.length
            ? suggestions
            : [{ book_idx: bookIdx, name: reference.book_name ?? '' }],
        }
      : null,
  })
}

function QuickInput({ onAdd }: { onAdd: (passages: PassageDraft[]) => void }) {
  const [text, setText] = useState('')
  const [errors, setErrors] = useState<string[]>([])
  const parse = useMutation({
    mutationFn: api.bible.parseReference,
    onSuccess: (references) => {
      const passages: PassageDraft[] = []
      const failed: string[] = []
      for (const reference of references) {
        const draft = reference.error ? null : toDraft(reference)
        if (draft) passages.push(draft)
        else failed.push(`${reference.input}: ${reference.error ?? 'không nhận dạng được'}`)
      }
      setErrors(failed)
      if (!failed.length) setText('')
      onAdd(passages)
    },
  })

  return (
    <form
      className="mb-4 space-y-2"
      onSubmit={(e) => {
        e.preventDefault()
        if (text.trim()) parse.mutate(text)
      }}
    >
      <div className="flex gap-1.5">
        <IconInput
          icon={Zap}
          aria-label="Nhập nhanh địa chỉ"
          placeholder="Nhập nhanh: Cvu 6:4; Khai huyen 12:11"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <IconButton
          type="submit"
          variant="secondary"
          label="Thêm vào danh sách"
          hint={
            'Thêm vào danh sách (Enter).\nNhiều địa chỉ cách nhau bằng dấu “;”, gõ không dấu cũng được.'
          }
          icon={CornerDownLeft}
          busy={parse.isPending}
        />
      </div>
      {errors.map((error) => (
        <Notice key={error} tone="error">
          {error}
        </Notice>
      ))}
      <ErrorNotice error={parse.error} />
    </form>
  )
}

export function PassageList({
  passages,
  preview,
  sermon = false,
  onChange,
}: {
  passages: PassageDraft[]
  preview: Preview | undefined
  /** Bài giảng: có ô địa chỉ trên slide (sửa được) và phải xác nhận đoạn dài. */
  sermon?: boolean
  /** Nhận hàm biến đổi để nhiều thay đổi liên tiếp không ghi đè nhau. */
  onChange: (change: (passages: PassageDraft[]) => PassageDraft[]) => void
}) {
  const books = useBooks()
  const needsConfirmation = new Set(
    preview?.issues.filter((i) => i.code === 'long_passage').map((i) => i.ref),
  )

  return (
    <>
      <QuickInput onAdd={(added) => onChange((list) => [...list, ...added])} />
      <ErrorNotice error={books.error} />
      <SortableList
        items={passages}
        getId={(p) => p.id}
        onReorder={(ordered) => onChange(() => ordered)}
      >
        {(passage) => (
          <PassageRow
            passage={passage}
            books={books.data ?? []}
            sermon={sermon}
            computedLabel={preview?.tables.find((t) => t.passage_id === passage.id)?.label}
            needsConfirmation={needsConfirmation.has(passage.id)}
            onChange={(patch) =>
              onChange((list) => list.map((p) => (p.id === passage.id ? { ...p, ...patch } : p)))
            }
            onRemove={() => onChange((list) => list.filter((p) => p.id !== passage.id))}
          />
        )}
      </SortableList>
      <Button
        variant="ghost"
        icon={Plus}
        className="mt-2 w-full border border-dashed border-line-strong"
        onClick={() => onChange((list) => [...list, newPassage()])}
      >
        Thêm đoạn
      </Button>
    </>
  )
}
