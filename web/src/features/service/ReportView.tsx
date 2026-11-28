/** Báo cáo giao file (spec mục 11): số liệu trên cùng, chi tiết thu gọn. */
import { ExternalLink } from 'lucide-react'
import { IssueList } from '../../components/IssueList'
import { Badge, Disclosure, Notice } from '../../components/ui'
import type { Report } from '../../lib/types'

function Bullets({ items }: { items: string[] }) {
  return (
    <ul className="list-disc space-y-1 pl-5 text-muted">
      {items.map((item, i) => (
        <li key={i}>{item}</li>
      ))}
    </ul>
  )
}

export function ReportView({ report }: { report: Report }) {
  const { counts } = report
  const boundary = (part: number) => {
    const found = report.boundaries.find((b) => b.part === part)
    return found ? `Slide ${found.first}–${found.last}` : undefined
  }
  const stats = [
    { label: 'Tổng', value: counts.total, hint: `Gồm ${counts.cover} slide bìa` },
    { label: 'Bài hát', value: counts.part1, hint: boundary(1) },
    { label: 'Đối đáp', value: counts.part2, hint: boundary(2) },
    { label: 'Bài giảng', value: counts.part3, hint: boundary(3) },
  ]
  const spelling = Object.entries(report.spelling)

  return (
    <div className="space-y-4 text-sm">
      {report.checks.length > 0 && (
        <Notice tone="error">
          <p className="font-semibold">Kiểm tra file phát hiện lỗi</p>
          <Bullets items={report.checks} />
        </Notice>
      )}
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.label} className="rounded-xl bg-raised px-3 py-3 text-center">
            <dd className="text-2xl font-semibold tabular-nums">{stat.value}</dd>
            <dt className="text-xs text-muted">{stat.label}</dt>
            {stat.hint && <p className="mt-0.5 text-xs text-faint">{stat.hint}</p>}
          </div>
        ))}
      </dl>
      {report.shrunk.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-muted">Hạ cỡ chữ</span>
          {report.shrunk.map((s) => (
            <Badge
              key={s.number}
              tone={s.exceptional ? 'error' : 'warning'}
              hint={`Phần ${s.part} · ${s.label}${s.exceptional ? '\nDưới 36pt (ngoại lệ)' : ''}`}
            >
              {s.number} · {s.size}pt
            </Badge>
          ))}
        </div>
      )}
      {report.sources.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-muted">Nguồn</span>
          {report.sources.map((s, i) =>
            s.url ? (
              <a
                key={i}
                href={s.url}
                target="_blank"
                rel="noreferrer"
                title={`vietchristian.com${s.fetched_at ? ` · tra ngày ${s.fetched_at}` : ''}`}
                className="inline-flex items-center gap-1.5 rounded-full bg-accent/15 px-2.5 py-0.5 text-xs font-medium text-accent-fg hover:bg-accent/25"
              >
                {s.label}
                <ExternalLink className="size-3" aria-hidden />
              </a>
            ) : (
              <Badge key={i} tone="warning" hint="Dán tay, không lấy từ vietchristian.com">
                {s.label}
              </Badge>
            ),
          )}
        </div>
      )}
      <IssueList issues={report.issues} />
      <div className="space-y-2">
        {counts.songs.length > 0 && (
          <Disclosure title="Slide theo bài" count={counts.songs.length}>
            <ul className="space-y-1">
              {counts.songs.map((s, i) => (
                <li key={i} className="flex justify-between gap-3">
                  <span className="truncate">{s.title}</span>
                  <span className="shrink-0 text-muted">{s.slides} slide</span>
                </li>
              ))}
            </ul>
          </Disclosure>
        )}
        {spelling.length > 0 && (
          <Disclosure title="Nghi lỗi chính tả" tone="warning" count={spelling.length}>
            {spelling.map(([song, warnings]) => (
              <div key={song} className="mb-2 last:mb-0">
                <p className="font-medium">{song}</p>
                <Bullets items={warnings} />
              </div>
            ))}
          </Disclosure>
        )}
        <Disclosure title="Giả định đã dùng" count={report.assumptions.length}>
          <Bullets items={report.assumptions} />
        </Disclosure>
      </div>
    </div>
  )
}
