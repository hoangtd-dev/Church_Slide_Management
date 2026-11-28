/** Ô chọn sách: gõ để tìm, không cần dấu. */
import { ChevronsUpDown } from 'lucide-react'
import { useId, useState } from 'react'
import { searchKey } from '../lib/text'
import type { Book } from '../lib/types'

export function BookSelect({
  books,
  value,
  onChange,
}: {
  books: Book[]
  value: number | null
  onChange: (bookIdx: number) => void
}) {
  const [query, setQuery] = useState<string | null>(null)
  const [active, setActive] = useState(0)
  const listId = useId()
  const selected = books.find((b) => b.idx === value)

  const key = searchKey(query ?? '')
  const matches = key
    ? books
        .map((book) => {
          const keys = book.aliases.map(searchKey)
          const rank = keys.some((k) => k.startsWith(key))
            ? 0
            : keys.some((k) => k.includes(key))
              ? 1
              : 2
          return { book, rank }
        })
        .filter((m) => m.rank < 2)
        .sort((a, b) => a.rank - b.rank || a.book.idx - b.book.idx)
        .map((m) => m.book)
    : books

  const choose = (book: Book) => {
    onChange(book.idx)
    setQuery(null)
  }

  return (
    <div className="relative">
      <ChevronsUpDown
        className="pointer-events-none absolute top-1/2 right-3 size-4 -translate-y-1/2 text-faint"
        aria-hidden
      />
      <input
        className="field pr-9"
        role="combobox"
        aria-expanded={query !== null}
        aria-controls={listId}
        placeholder="Chọn sách…"
        value={query ?? selected?.name ?? ''}
        onFocus={(e) => {
          setQuery('')
          setActive(0)
          e.target.select()
        }}
        onBlur={() => setQuery(null)}
        onChange={(e) => {
          setQuery(e.target.value)
          setActive(0)
        }}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown') setActive((i) => Math.min(i + 1, matches.length - 1))
          else if (e.key === 'ArrowUp') setActive((i) => Math.max(i - 1, 0))
          else if (e.key === 'Enter' && matches[active]) {
            choose(matches[active])
            e.currentTarget.blur()
          } else if (e.key === 'Escape') e.currentTarget.blur()
          else return
          e.preventDefault()
        }}
      />
      {query !== null && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-20 mt-1 max-h-60 w-full min-w-52 animate-enter overflow-y-auto rounded-lg border border-line-strong bg-raised p-1 shadow-pop"
        >
          {matches.map((book, index) => (
            <li key={book.idx} role="option" aria-selected={book.idx === value}>
              <button
                type="button"
                className={`block w-full rounded-md px-2.5 py-1.5 text-left text-sm ${index === active ? 'bg-accent/20 text-fg' : 'text-muted hover:bg-hover hover:text-fg'}`}
                onMouseDown={(e) => {
                  e.preventDefault()
                  choose(book)
                  ;(document.activeElement as HTMLElement | null)?.blur()
                }}
              >
                {book.name}
              </button>
            </li>
          ))}
          {!matches.length && <li className="px-2.5 py-1.5 text-sm text-faint">Không tìm thấy</li>}
        </ul>
      )}
    </div>
  )
}
