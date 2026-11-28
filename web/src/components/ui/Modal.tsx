import { X } from 'lucide-react'
import { useEffect, useRef, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { IconButton } from './Button'
import { cx } from './cx'

export function Modal({
  title,
  onClose,
  size = 'lg',
  children,
}: {
  title: string
  onClose: () => void
  size?: 'sm' | 'lg'
  children: ReactNode
}) {
  const panel = useRef<HTMLDivElement>(null)

  // Đưa focus vào hộp thoại và trả lại khi đóng.
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null
    if (!panel.current?.contains(document.activeElement)) panel.current?.focus()
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = ''
      previous?.focus()
    }
  }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return createPortal(
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/70 p-4 backdrop-blur-sm sm:pt-16"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        ref={panel}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        tabIndex={-1}
        className={cx(
          'w-full animate-enter rounded-2xl border border-line-strong bg-panel p-5 shadow-pop outline-none',
          size === 'sm' ? 'max-w-sm' : 'max-w-4xl',
        )}
      >
        <header className="mb-4 flex items-center justify-between gap-3">
          <h3 className="font-semibold">{title}</h3>
          <IconButton label="Đóng" icon={X} size="sm" onClick={onClose} />
        </header>
        {children}
      </div>
    </div>,
    document.body,
  )
}
