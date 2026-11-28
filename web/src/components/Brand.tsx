import { cx } from './ui'

/** Biểu tượng và tên ứng dụng. */
export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className={cx('flex items-center gap-2.5', !compact && 'flex-col gap-3')}>
      <img src="/favicon.svg" alt="" className={compact ? 'size-8' : 'size-14 drop-shadow-lg'} />
      <span
        className={cx(
          'font-semibold tracking-tight',
          compact ? 'hidden text-sm md:inline' : 'text-xl',
        )}
      >
        Slide thờ phượng
      </span>
    </div>
  )
}
