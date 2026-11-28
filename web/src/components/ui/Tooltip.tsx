/** Tooltip vẽ ở tầng body (không bị khung cuộn cắt), hiện khi rê chuột hoặc focus bàn phím. */
import { CircleQuestionMark } from 'lucide-react'
import {
  cloneElement,
  useCallback,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ReactElement,
  type ReactNode,
} from 'react'
import { createPortal } from 'react-dom'
import { cx } from './cx'

const HOVER_DELAY = 150
const GAP = 8

export function Tooltip({
  content,
  children,
  className,
  pressToOpen = false,
}: {
  content: ReactNode
  children: ReactElement<{ 'aria-describedby'?: string }>
  className?: string
  /** Mở bằng cách bấm (cho nút trợ giúp trên màn hình cảm ứng). */
  pressToOpen?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [position, setPosition] = useState<{ top: number; left: number }>()
  const anchor = useRef<HTMLSpanElement>(null)
  const bubble = useRef<HTMLDivElement>(null)
  const timer = useRef<number>(undefined)
  const id = useId()

  const hide = useCallback(() => {
    window.clearTimeout(timer.current)
    setOpen(false)
    setPosition(undefined)
  }, [])
  const show = (delay: number) => {
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setOpen(true), delay)
  }

  useEffect(() => () => window.clearTimeout(timer.current), [])

  // Đặt phía trên phần tử; hết chỗ thì lật xuống dưới; luôn nằm trong màn hình.
  useLayoutEffect(() => {
    if (!open || !anchor.current || !bubble.current) return
    const target = anchor.current.getBoundingClientRect()
    const { width, height } = bubble.current.getBoundingClientRect()
    const above = target.top - height - GAP
    const centered = target.left + target.width / 2 - width / 2
    setPosition({
      top: above >= GAP ? above : target.bottom + GAP,
      left: Math.max(GAP, Math.min(centered, window.innerWidth - width - GAP)),
    })
  }, [open, content])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && hide()
    window.addEventListener('scroll', hide, true)
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('scroll', hide, true)
      window.removeEventListener('keydown', onKey)
    }
  }, [open, hide])

  if (!content) return children

  return (
    <>
      <span
        ref={anchor}
        // Nút bị vô hiệu không phát sự kiện chuột, nên để khung bọc nhận thay.
        className={cx('inline-flex [&>:disabled]:pointer-events-none', className)}
        onPointerEnter={() => show(HOVER_DELAY)}
        onPointerLeave={hide}
        onPointerDown={pressToOpen ? undefined : hide}
        onClick={pressToOpen ? () => show(0) : undefined}
        onFocus={(e) => e.target.matches(':focus-visible') && show(0)}
        onBlur={hide}
      >
        {cloneElement(children, { 'aria-describedby': open ? id : undefined })}
      </span>
      {open &&
        createPortal(
          <div
            ref={bubble}
            id={id}
            role="tooltip"
            className="pointer-events-none fixed z-100 max-w-72 rounded-lg border border-line-strong bg-hover px-2.5 py-1.5 text-xs leading-relaxed whitespace-pre-line text-fg shadow-pop"
            style={{ ...(position ?? { top: 0, left: 0 }), opacity: position ? 1 : 0 }}
          >
            {content}
          </div>,
          document.body,
        )}
    </>
  )
}

/** Nút "?" thay cho đoạn giải thích dài trên màn hình. */
export function InfoTip({ text, label = 'Giải thích' }: { text: ReactNode; label?: string }) {
  return (
    <Tooltip content={text} pressToOpen>
      <button
        type="button"
        aria-label={label}
        className="inline-flex size-5 items-center justify-center rounded-full text-faint transition hover:text-accent-fg"
      >
        <CircleQuestionMark className="size-4" aria-hidden />
      </button>
    </Tooltip>
  )
}
