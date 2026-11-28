/** Cột tóm tắt: số slide, việc cần xử lý và nút tạo file. */
import { CircleCheck, Sparkles } from 'lucide-react'
import { IssueList } from '../../components/IssueList'
import { Button, Card, Disclosure, ErrorNotice, Spinner, Tooltip } from '../../components/ui'
import type { Issue, Preview } from '../../lib/types'

function Counts({ preview }: { preview: Preview | undefined }) {
  const counts = preview?.counts
  const parts = [
    { label: 'Bài hát', value: counts?.part1 },
    { label: 'Đối đáp', value: counts?.part2 },
    { label: 'Bài giảng', value: counts?.part3 },
  ]
  return (
    <div className="space-y-3">
      <p className="flex items-baseline gap-2">
        <span className="text-5xl font-semibold tracking-tight tabular-nums">
          {counts?.total ?? '–'}
        </span>
        <span className="text-muted">slide</span>
      </p>
      <dl className="grid grid-cols-3 gap-2">
        {parts.map((part) => (
          <div key={part.label} className="rounded-lg bg-raised px-2 py-2 text-center">
            <dd className="text-lg font-semibold tabular-nums">{part.value ?? '–'}</dd>
            <dt className="text-xs text-faint">{part.label}</dt>
          </div>
        ))}
      </dl>
    </div>
  )
}

export function SummaryPanel({
  preview,
  previewError,
  isUpdating,
  blockers,
  generateError,
  isGenerating,
  onGenerate,
}: {
  preview: Preview | undefined
  previewError: Error | null
  isUpdating: boolean
  blockers: string[]
  generateError: Error | null
  isGenerating: boolean
  onGenerate: () => void
}) {
  const issues = preview?.issues ?? []
  const errors: Issue[] = [
    ...blockers.map((message) => ({
      message,
      code: 'blocker',
      severity: 'error' as const,
      part: null,
      ref: null,
    })),
    ...issues.filter((i) => i.severity === 'error'),
  ]
  const warnings = issues.filter((i) => i.severity === 'warning')
  const shrunk = preview?.slides.filter((s) => s.shrunk) ?? []
  const ready = !!preview && !isUpdating && !previewError && !errors.length
  const waiting = errors.length ? `Còn ${errors.length} mục cần xử lý` : 'Đang chuẩn bị xem trước'

  const generateButton = (
    <Tooltip content={!ready && !isGenerating ? waiting : null} className="w-full">
      <Button
        variant="primary"
        size="lg"
        icon={Sparkles}
        className="w-full"
        disabled={!ready}
        busy={isGenerating}
        onClick={onGenerate}
      >
        {isGenerating ? 'Đang tạo…' : 'Tạo slide'}
      </Button>
    </Tooltip>
  )

  return (
    <Card>
      <div className="space-y-4">
        <Counts preview={preview} />
        <div className="min-h-5">
          {isUpdating ? (
            <Spinner label="Đang cập nhật…" />
          ) : (
            ready && (
              <p className="flex items-center gap-2 text-sm text-success">
                <CircleCheck className="size-4" aria-hidden />
                Sẵn sàng
              </p>
            )
          )}
        </div>
        <ErrorNotice error={previewError} />
        <IssueList issues={errors} />
        {(warnings.length > 0 || shrunk.length > 0) && (
          <Disclosure title="Cảnh báo" tone="warning" count={warnings.length + shrunk.length}>
            <div className="space-y-1.5">
              <IssueList issues={warnings} />
              {shrunk.length > 0 && (
                <p className="text-muted">
                  Slide hạ cỡ chữ:{' '}
                  {shrunk.map((s) => `${s.number} (${s.paragraphs[0]?.size}pt)`).join(', ')}
                </p>
              )}
            </div>
          </Disclosure>
        )}
        {!!preview?.tables.length && (
          <Disclosure title="Nguyên văn Kinh Thánh" count={preview.tables.length}>
            <div className="max-h-80 space-y-3 overflow-y-auto">
              {preview.tables.map((table, i) => (
                <table key={i} className="w-full text-xs">
                  <caption className="mb-1 text-left font-semibold text-accent-fg">
                    {table.label} · {table.verses.length} câu
                  </caption>
                  <tbody>
                    {table.verses.map((v, j) => (
                      <tr key={j} className="border-t border-line align-top">
                        <td className="w-8 py-1 text-faint">{v.number}</td>
                        <td className="py-1">{v.text}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ))}
            </div>
          </Disclosure>
        )}
        <ErrorNotice error={generateError} />
        <div className="hidden lg:block">{generateButton}</div>
        {/* Màn hình hẹp: nút tạo luôn nằm ở đáy, không phải cuộn xuống cuối trang. */}
        <div className="fixed inset-x-0 bottom-0 z-30 flex items-center gap-4 border-t border-line bg-canvas/90 px-4 py-3 backdrop-blur-md lg:hidden">
          <p className="text-sm whitespace-nowrap">
            <strong className="text-xl tabular-nums">{preview?.counts.total ?? '–'}</strong> slide
            {errors.length > 0 && <span className="block text-xs text-danger">{errors.length} lỗi</span>}
          </p>
          <div className="flex-1">{generateButton}</div>
        </div>
      </div>
    </Card>
  )
}
