import type { LucideIcon } from 'lucide-react'
import { LoaderCircle } from 'lucide-react'
import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from 'react'
import { cx } from './cx'
import { Tooltip } from './Tooltip'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'
type Size = 'sm' | 'md' | 'lg'

const BASE =
  'inline-flex shrink-0 items-center justify-center gap-2 rounded-lg font-medium whitespace-nowrap transition active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-40 disabled:active:scale-100'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-accent text-white shadow-glow hover:bg-accent-hover disabled:shadow-none',
  secondary: 'border border-line bg-raised text-fg hover:border-line-strong hover:bg-hover',
  ghost: 'text-muted hover:bg-hover hover:text-fg',
  danger: 'text-muted hover:bg-danger/15 hover:text-danger',
}

const SIZES: Record<Size, string> = {
  sm: 'h-8 px-2.5 text-xs',
  md: 'h-10 px-3.5 text-sm',
  lg: 'h-12 px-5 text-base',
}

const ICON_SIZES: Record<Size, string> = { sm: 'size-8', md: 'size-10', lg: 'size-12' }

interface Appearance {
  variant?: Variant
  size?: Size
  icon?: LucideIcon
}

export function Button({
  variant = 'secondary',
  size = 'md',
  icon: Icon,
  busy = false,
  className,
  children,
  disabled,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & Appearance & { busy?: boolean }) {
  const Shown = busy ? LoaderCircle : Icon
  return (
    <button
      type="button"
      className={cx(BASE, VARIANTS[variant], SIZES[size], className)}
      disabled={disabled || busy}
      {...props}
    >
      {Shown && <Shown className={cx('size-4', busy && 'animate-spin')} aria-hidden />}
      {children}
    </button>
  )
}

/** Nút chỉ có biểu tượng; `label` là tên cho trình đọc màn hình và nội dung tooltip. */
export function IconButton({
  label,
  hint,
  icon: Icon,
  variant = 'ghost',
  size = 'md',
  busy = false,
  className,
  disabled,
  ...props
}: Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'children'> &
  Appearance & { label: string; icon: LucideIcon; hint?: ReactNode; busy?: boolean }) {
  const Shown = busy ? LoaderCircle : Icon
  return (
    <Tooltip content={hint ?? label}>
      <button
        type="button"
        aria-label={label}
        className={cx(BASE, VARIANTS[variant], ICON_SIZES[size], className)}
        disabled={disabled || busy}
        {...props}
      >
        <Shown className={cx('size-4', busy && 'animate-spin')} aria-hidden />
      </button>
    </Tooltip>
  )
}

/** Liên kết trông như nút (ví dụ tải file). */
export function LinkButton({
  variant = 'primary',
  size = 'md',
  icon: Icon,
  className,
  children,
  ...props
}: AnchorHTMLAttributes<HTMLAnchorElement> & Appearance) {
  return (
    <a className={cx(BASE, VARIANTS[variant], SIZES[size], className)} {...props}>
      {Icon && <Icon className="size-4" aria-hidden />}
      {children}
    </a>
  )
}
