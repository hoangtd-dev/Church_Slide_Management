/** Danh sách câu có checkbox; kéo chuột (hoặc Shift + bấm) để chọn / bỏ một khoảng. */
import { CheckCheck, Square } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Badge, cx, IconButton, InfoTip } from './ui'

interface ChecklistItem {
  id: number
  number: number | null
  text: string
}

export function VerseChecklist({
  items,
  selected,
  onChange,
}: {
  items: ChecklistItem[]
  selected: number[]
  onChange: (ids: number[]) => void
}) {
  const [drag, setDrag] = useState<{ from: number; to: number; on: boolean } | null>(null)
  const anchor = useRef(0)
  const list = useRef<HTMLUListElement>(null)
  const positioned = useRef(false)
  const chosen = new Set(selected)

  // Lần đầu có lựa chọn sẵn (ví dụ tải câu 16–17): cuộn danh sách tới câu đầu tiên được chọn.
  useEffect(() => {
    const first = items.findIndex((item) => selected.includes(item.id))
    if (positioned.current || first < 0 || !list.current) return
    positioned.current = true
    const row = list.current.children[first] as HTMLElement
    list.current.scrollTop = row.offsetTop
  }, [items, selected])

  const apply = (from: number, to: number, on: boolean) => {
    positioned.current = true // người dùng đã tự chọn: không tự cuộn nữa
    const next = new Set(selected)
    for (let i = Math.min(from, to); i <= Math.max(from, to); i++) {
      if (on) next.add(items[i].id)
      else next.delete(items[i].id)
    }
    onChange(items.map((item) => item.id).filter((id) => next.has(id)))
  }

  // Kết thúc kéo kể cả khi thả chuột ngoài danh sách.
  useEffect(() => {
    if (!drag) return
    const finish = () => {
      apply(drag.from, drag.to, drag.on)
      setDrag(null)
    }
    window.addEventListener('mouseup', finish, { once: true })
    return () => window.removeEventListener('mouseup', finish)
  })

  const isChecked = (index: number) => {
    if (drag && index >= Math.min(drag.from, drag.to) && index <= Math.max(drag.from, drag.to))
      return drag.on
    return chosen.has(items[index].id)
  }

  return (
    <div>
      <div className="mb-2 flex items-center gap-1">
        <Badge tone="accent">
          {items.filter((i) => chosen.has(i.id)).length}/{items.length} câu
        </Badge>
        <InfoTip text="Kéo chuột (hoặc Shift + bấm) để chọn một khoảng câu." />
        <span className="flex-1" />
        <IconButton
          label="Chọn hết"
          icon={CheckCheck}
          size="sm"
          onClick={() => onChange(items.map((i) => i.id))}
        />
        <IconButton label="Bỏ hết" icon={Square} size="sm" onClick={() => onChange([])} />
      </div>
      <ul
        ref={list}
        className="relative max-h-72 divide-y divide-line overflow-y-auto rounded-lg border border-line bg-canvas/60 select-none"
      >
        {items.map((item, index) => (
          <li
            key={item.id}
            className={cx(
              'flex cursor-pointer gap-2.5 px-3 py-2 text-sm transition-colors',
              isChecked(index) ? 'bg-accent/10' : 'text-faint hover:bg-hover',
            )}
            onMouseDown={(e) => {
              if (e.button !== 0) return
              e.preventDefault()
              if (e.shiftKey) {
                apply(anchor.current, index, chosen.has(items[anchor.current]?.id))
                return
              }
              anchor.current = index
              setDrag({ from: index, to: index, on: !chosen.has(item.id) })
            }}
            onMouseEnter={() => drag && setDrag({ ...drag, to: index })}
          >
            <input
              type="checkbox"
              className="mt-0.5 size-4 shrink-0 accent-accent"
              checked={isChecked(index)}
              aria-label={`Câu ${item.number ?? index + 1}`}
              onMouseDown={(e) => e.stopPropagation()}
              onChange={(e) => {
                anchor.current = index
                apply(index, index, e.target.checked)
              }}
            />
            <span>
              {item.number !== null && (
                <strong className="mr-1.5 text-accent-fg">{item.number}</strong>
              )}
              {item.text}
            </span>
          </li>
        ))}
      </ul>
    </div>
  )
}
