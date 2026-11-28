/** Thông báo, nhãn trạng thái và vòng chờ. */
import { CircleAlert, Info, LoaderCircle, TriangleAlert, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { cx } from './cx'
import { Tooltip } from './Tooltip'

type Tone = 'neutral' | 'accent' | 'success' | 'info' | 'warning' | 'error'

const BADGE_TONES: Record<Tone, string> = {
  neutral: 'bg-hover text-muted',
  accent: 'bg-accent/15 text-accent-fg',
  success: 'bg-success/15 text-success',
  info: 'bg-info/15 text-info',
  warning: 'bg-warning/15 text-warning',
  error: 'bg-danger/15 text-danger',
}

export function Badge({
  tone = 'neutral',
  icon: Icon,
  hint,
  children,
}: {
  tone?: Tone
  icon?: LucideIcon
  hint?: ReactNode
  children: ReactNode
}) {
  const badge = (
    <span
      tabIndex={hint ? 0 : undefined}
      className={cx(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap',
        BADGE_TONES[tone],
      )}
    >
      {Icon && <Icon className="size-3.5" aria-hidden />}
      {children}
    </span>
  )
  return hint ? <Tooltip content={hint}>{badge}</Tooltip> : badge
}

const NOTICES: Record<'error' | 'warning' | 'info', { icon: LucideIcon; style: string }> = {
  error: { icon: CircleAlert, style: 'border-danger/30 bg-danger/10 [&>svg]:text-danger' },
  warning: { icon: TriangleAlert, style: 'border-warning/30 bg-warning/10 [&>svg]:text-warning' },
  info: { icon: Info, style: 'border-info/30 bg-info/10 [&>svg]:text-info' },
}

export function Notice({
  tone = 'info',
  children,
}: {
  tone?: keyof typeof NOTICES
  children: ReactNode
}) {
  const { icon: Icon, style } = NOTICES[tone]
  return (
    <div className={cx('flex animate-enter gap-2.5 rounded-lg border px-3 py-2.5 text-sm', style)}>
      <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}

export function ErrorNotice({ error }: { error: Error | null | undefined }) {
  return error ? <Notice tone="error">{error.message}</Notice> : null
}

export function Spinner({ label = 'Đang tải…' }: { label?: string }) {
  return (
    <p role="status" className="flex items-center gap-2 text-sm text-muted">
      <LoaderCircle className="size-4 animate-spin text-accent" aria-hidden />
      {label}
    </p>
  )
}
