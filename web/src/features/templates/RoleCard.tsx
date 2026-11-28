/** Một vai trò slide: ảnh thu nhỏ của slide đang chọn và ô đổi slide. */
import { ImageOff } from 'lucide-react'
import { cx, InfoTip } from '../../components/ui'
import { apiUrl } from '../../lib/api'
import type { SlideRole, TemplateDetail } from '../../lib/types'
import { ROLE_HINTS, ROLE_NAMES } from './roles'

export function RoleCard({
  role,
  detail,
  value,
  onChange,
}: {
  role: SlideRole
  detail: TemplateDetail
  value: number | undefined
  onChange: (slide: number | undefined) => void
}) {
  const { slides } = detail.template.analysis
  const slide = slides.find((s) => s.index === value)
  const image = slide?.bg_image ? detail.media[slide.bg_image] : undefined
  const missing = detail.missing_roles.includes(role)

  return (
    <div
      className={cx(
        'space-y-2 rounded-xl border bg-raised/50 p-2.5',
        missing ? 'border-danger/60' : 'border-line',
      )}
    >
      <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-lg bg-canvas">
        {image && (
          <img src={apiUrl(image)} alt="" className="absolute inset-0 size-full object-cover" />
        )}
        {image && !!slide?.overlay_alpha && (
          <span
            className="absolute inset-0 bg-black"
            style={{ opacity: slide.overlay_alpha / 100000 }}
          />
        )}
        {slide ? (
          <span className="relative line-clamp-3 px-3 text-center text-xs font-semibold text-white drop-shadow">
            {slide.texts.join(' / ')}
          </span>
        ) : (
          <ImageOff className="size-5 text-faint" aria-label="Chưa chọn slide" />
        )}
      </div>
      <div className="flex items-center justify-between gap-1">
        <span className="truncate text-xs font-medium">{ROLE_NAMES[role]}</span>
        <InfoTip text={ROLE_HINTS[role]} label={`Giải thích: ${ROLE_NAMES[role]}`} />
      </div>
      <select
        className="field !min-h-9 !py-1.5 text-xs"
        aria-label={`Slide cho ${ROLE_NAMES[role]}`}
        value={value ?? ''}
        onChange={(e) => onChange(Number(e.target.value) || undefined)}
      >
        <option value="">Chưa chọn</option>
        {slides.map((s) => (
          <option key={s.index} value={s.index}>
            Slide {s.index}
            {s.texts.length > 0 && ` · ${s.texts.join(' / ').slice(0, 40)}`}
          </option>
        ))}
      </select>
    </div>
  )
}
