/** Vẽ một SlideSpec bằng CSS từ chính hình học backend đã tính. */
import { CircleAlert, Pencil } from 'lucide-react'
import type { CSSProperties } from 'react'
import { apiUrl } from '../lib/api'
import type { Paragraph, Rect, RenderContext, SlideSpec } from '../lib/types'
import { cx, Tooltip } from './ui'

const EMU_PER_PT = 12700
const TEXT_INSET = { x: 91440, y: 45720 }

export function SlidePreview({ slide, render }: { slide: SlideSpec; render: RenderContext }) {
  const { slide_width: width, slide_height: height } = render
  const percent = (value: number, total: number) => `${(value / total) * 100}%`
  const place = (rect: Rect): CSSProperties => ({
    position: 'absolute',
    left: percent(rect.x, width),
    top: percent(rect.y, height),
    width: percent(rect.cx, width),
    height: percent(rect.cy, height),
  })
  /** Đổi point sang đơn vị theo bề rộng khung xem trước. */
  const points = (value: number) => `${((value * EMU_PER_PT) / width) * 100}cqw`
  const color = (name: string) => render.theme_colors[name] ?? '#ffffff'

  const textStyle = (paragraph: Omit<Paragraph, 'text'>): CSSProperties => ({
    fontSize: points(paragraph.size),
    fontStyle: paragraph.italic ? 'italic' : 'normal',
    color: color(paragraph.color),
    letterSpacing: points(2),
    lineHeight: 1.77,
    fontWeight: 700,
    textAlign: 'center',
    margin: 0,
  })
  const padding = `${(TEXT_INSET.y / width) * 100}cqw ${(TEXT_INSET.x / width) * 100}cqw`
  const path = slide.bg_image ? render.media[slide.bg_image] : undefined
  const background = path ? apiUrl(path) : undefined

  return (
    <div
      className="slide-canvas relative w-full overflow-hidden rounded-lg bg-raised"
      style={{ aspectRatio: `${width} / ${height}` }}
    >
      {background && (
        <img src={background} alt="" className="absolute inset-0 size-full object-cover" />
      )}
      {slide.overlay_alpha > 0 && (
        <div
          className="absolute inset-0 bg-black"
          style={{ opacity: slide.overlay_alpha / 100000 }}
        />
      )}
      {slide.lines.map((line, index) => (
        <div
          key={index}
          style={{ ...place(line), height: 1, background: color('bg1') }}
          aria-hidden
        />
      ))}
      {slide.ref_rect && (
        <div style={{ ...place(slide.ref_rect), border: `1px solid ${color('bg1')}` }} />
      )}
      {slide.textbox && slide.paragraphs.length > 0 && (
        <div style={{ ...place(slide.textbox), padding }}>
          {slide.paragraphs.map((paragraph, index) => (
            <p key={index} style={textStyle(paragraph)}>
              {paragraph.text}
            </p>
          ))}
        </div>
      )}
      {slide.ref_label && slide.ref_textbox && slide.ref_style && (
        <div style={{ ...place(slide.ref_textbox), padding }}>
          <p style={{ ...textStyle(slide.ref_style), whiteSpace: 'nowrap' }}>{slide.ref_label}</p>
        </div>
      )}
    </div>
  )
}

export function SlideThumbnail({
  slide,
  render,
  onClick,
}: {
  slide: SlideSpec
  render: RenderContext
  onClick?: () => void
}) {
  const border = slide.warnings.length
    ? 'border-danger'
    : slide.shrunk
      ? 'border-warning/70'
      : 'border-line'
  const frame = (
    <button
      type="button"
      aria-label={`Slide ${slide.number}`}
      onClick={onClick}
      disabled={!onClick}
      className={cx(
        'group relative block w-full rounded-xl border-2 p-0.5 text-left transition',
        border,
        onClick && 'hover:-translate-y-0.5 hover:border-accent hover:shadow-pop',
      )}
    >
      <SlidePreview slide={slide} render={render} />
      {onClick && (
        <span className="absolute top-2 right-2 rounded-md bg-black/70 p-1.5 opacity-0 transition group-hover:opacity-100 group-focus-visible:opacity-100">
          <Pencil className="size-3.5 text-white" aria-hidden />
        </span>
      )}
    </button>
  )

  return (
    <div>
      {slide.warnings.length ? (
        <Tooltip content={slide.warnings.join('\n')} className="w-full">
          {frame}
        </Tooltip>
      ) : (
        frame
      )}
      <div className="mt-1 flex items-center gap-1.5 px-1 text-xs text-faint">
        <span className="tabular-nums">{slide.number}</span>
        {slide.warnings.length > 0 && (
          <CircleAlert className="size-3.5 text-danger" aria-label="Có cảnh báo" />
        )}
        {slide.shrunk && <span className="text-warning">{slide.paragraphs[0]?.size}pt</span>}
        {slide.edited && (
          <span className="ml-auto size-1.5 rounded-full bg-accent" aria-label="Đã sửa" />
        )}
      </div>
    </div>
  )
}
