/** Ô nhập, công tắc, nhóm lựa chọn và vùng thả file. */
import { Upload, type LucideIcon } from 'lucide-react'
import { useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { cx } from './cx'
import { InfoTip, Tooltip } from './Tooltip'

export function Field({
  label,
  hint,
  children,
}: {
  label: string
  hint?: ReactNode
  children: ReactNode
}) {
  return (
    <div className="relative">
      <label className="block">
        <span className={cx('mb-1.5 block text-xs font-medium text-muted', !!hint && 'pr-7')}>
          {label}
        </span>
        {children}
      </label>
      {/* Đặt ngoài <label> để bấm vào nhãn vẫn focus đúng ô nhập. */}
      {hint && (
        <span className="absolute -top-0.5 right-0">
          <InfoTip text={hint} label={`Giải thích: ${label}`} />
        </span>
      )}
    </div>
  )
}

/** Ô nhập có biểu tượng ở đầu. */
export function IconInput({
  icon: Icon,
  className,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { icon: LucideIcon }) {
  return (
    <span className={cx('relative block w-full', className)}>
      <Icon
        className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-faint"
        aria-hidden
      />
      <input className="field pl-9" {...props} />
    </span>
  )
}

export function Switch({
  label,
  checked,
  onChange,
  hint,
  disabled,
}: {
  label: string
  checked: boolean
  onChange: (checked: boolean) => void
  hint?: ReactNode
  disabled?: boolean
}) {
  return (
    <span className="inline-flex items-center gap-1.5">
      <button
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={disabled}
        onClick={() => onChange(!checked)}
        className="group inline-flex items-center gap-2 text-sm disabled:cursor-not-allowed disabled:opacity-40"
      >
        <span
          className={cx(
            'relative h-5 w-9 rounded-full transition',
            checked ? 'bg-accent' : 'bg-line-strong group-hover:bg-faint',
          )}
        >
          <span
            className={cx(
              'absolute top-0.5 left-0.5 size-4 rounded-full bg-white shadow transition',
              checked && 'translate-x-4',
            )}
          />
        </span>
        <span>{label}</span>
      </button>
      {hint && <InfoTip text={hint} label={`Giải thích: ${label}`} />}
    </span>
  )
}

export interface SegmentOption<T extends string> {
  value: T
  label: string
  icon?: LucideIcon
  hint?: string
  count?: number
}

export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  size = 'md',
}: {
  label: string
  options: SegmentOption<T>[]
  value: T
  onChange: (value: T) => void
  size?: 'sm' | 'md'
}) {
  return (
    <div
      role="radiogroup"
      aria-label={label}
      className="inline-flex max-w-full gap-0.5 overflow-x-auto rounded-lg border border-line bg-canvas p-0.5"
    >
      {options.map(({ value: option, label: text, icon: Icon, hint, count }) => (
        <Tooltip key={option} content={hint}>
          <button
            type="button"
            role="radio"
            aria-checked={value === option}
            onClick={() => onChange(option)}
            className={cx(
              'inline-flex items-center gap-1.5 rounded-md font-medium whitespace-nowrap transition',
              size === 'sm' ? 'h-7 px-2.5 text-xs' : 'h-8 px-3 text-sm',
              value === option ? 'bg-hover text-fg shadow-sm' : 'text-muted hover:text-fg',
            )}
          >
            {Icon && <Icon className="size-3.5" aria-hidden />}
            {text}
            {count !== undefined && <span className="text-xs text-faint">{count}</span>}
          </button>
        </Tooltip>
      ))}
    </div>
  )
}

/** Vùng chọn file: bấm hoặc kéo thả. */
export function FileDrop({
  label,
  accept,
  busy,
  onFile,
}: {
  label: string
  accept: string
  busy?: boolean
  onFile: (file: File) => void
}) {
  const [over, setOver] = useState(false)
  const pick = (file: File | undefined) => {
    if (file && !busy && file.name.toLowerCase().endsWith(accept)) onFile(file)
  }

  return (
    <label
      className={cx(
        'flex cursor-pointer items-center justify-center gap-3 rounded-xl border border-dashed px-4 py-6 text-sm transition focus-within:border-accent',
        over
          ? 'border-accent bg-accent/10 text-fg'
          : 'border-line-strong text-muted hover:border-accent hover:text-fg',
        busy && 'pointer-events-none opacity-50',
      )}
      onDragOver={(e) => {
        e.preventDefault()
        setOver(true)
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => {
        e.preventDefault()
        setOver(false)
        pick(e.dataTransfer.files[0])
      }}
    >
      <Upload className="size-5" aria-hidden />
      <span className="font-medium">{label}</span>
      <input
        type="file"
        accept={accept}
        className="sr-only"
        disabled={busy}
        onChange={(e) => {
          pick(e.target.files?.[0])
          e.target.value = ''
        }}
      />
    </label>
  )
}
