/** Khung trình bày: đầu trang, thẻ, khối thu gọn và trạng thái trống. */
import { ChevronDown, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { cx } from './cx'
import { InfoTip } from './Tooltip'

export function PageHeader({
  title,
  badge,
  actions,
}: {
  title: ReactNode
  badge?: ReactNode
  actions?: ReactNode
}) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex min-w-0 items-center gap-3">
        <h1 className="truncate text-2xl font-semibold tracking-tight">{title}</h1>
        {badge}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </header>
  )
}

export function Card({
  title,
  step,
  icon: Icon,
  hint,
  badge,
  actions,
  className,
  children,
}: {
  title?: string
  /** Số thứ tự bước trong quy trình. */
  step?: number
  icon?: LucideIcon
  hint?: ReactNode
  badge?: ReactNode
  actions?: ReactNode
  className?: string
  children: ReactNode
}) {
  return (
    <section
      className={cx('rounded-2xl border border-line bg-panel/90 p-4 shadow-sm sm:p-5', className)}
    >
      {(title || actions) && (
        <header className="mb-4 flex min-h-8 flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            {(step !== undefined || Icon) && (
              <span className="flex size-8 items-center justify-center rounded-lg bg-accent/15 text-sm font-semibold text-accent-fg">
                {Icon ? <Icon className="size-4" aria-hidden /> : step}
              </span>
            )}
            <h2 className="text-sm font-semibold">{title}</h2>
            {hint && <InfoTip text={hint} />}
            {badge}
          </div>
          {actions && <div className="flex items-center gap-1.5">{actions}</div>}
        </header>
      )}
      {children}
    </section>
  )
}

export function Disclosure({
  title,
  count,
  tone,
  children,
}: {
  title: string
  count?: number
  tone?: 'warning'
  children: ReactNode
}) {
  return (
    <details className="group rounded-lg border border-line bg-raised/50">
      <summary className="flex list-none items-center gap-2 px-3 py-2 text-sm font-medium [&::-webkit-details-marker]:hidden">
        <ChevronDown
          className="size-4 -rotate-90 text-faint transition group-open:rotate-0"
          aria-hidden
        />
        <span className="flex-1">{title}</span>
        {count !== undefined && (
          <span
            className={cx(
              'rounded-full px-2 text-xs',
              tone === 'warning' ? 'bg-warning/15 text-warning' : 'bg-hover text-muted',
            )}
          >
            {count}
          </span>
        )}
      </summary>
      <div className="border-t border-line px-3 py-2.5 text-sm">{children}</div>
    </details>
  )
}

export function EmptyState({
  icon: Icon,
  title,
  action,
}: {
  icon: LucideIcon
  title: string
  action?: ReactNode
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-xl border border-dashed border-line px-4 py-8 text-center">
      <span className="flex size-12 items-center justify-center rounded-2xl bg-raised text-faint">
        <Icon className="size-6" aria-hidden />
      </span>
      <p className="text-sm text-muted">{title}</p>
      {action}
    </div>
  )
}
