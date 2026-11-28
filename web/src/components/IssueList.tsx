import { CircleAlert, TriangleAlert } from 'lucide-react'
import type { Issue } from '../lib/types'
import { cx } from './ui'

export function IssueList({ issues }: { issues: Issue[] }) {
  if (!issues.length) return null
  return (
    <ul className="space-y-1.5">
      {issues.map((issue, index) => {
        const error = issue.severity === 'error'
        const Icon = error ? CircleAlert : TriangleAlert
        return (
          <li key={index} className="flex gap-2 text-sm">
            <Icon
              className={cx('mt-0.5 size-4 shrink-0', error ? 'text-danger' : 'text-warning')}
              aria-label={error ? 'Lỗi' : 'Cảnh báo'}
            />
            <span>
              {issue.part ? <span className="text-muted">Phần {issue.part} · </span> : null}
              {issue.message}
            </span>
          </li>
        )
      })}
    </ul>
  )
}
