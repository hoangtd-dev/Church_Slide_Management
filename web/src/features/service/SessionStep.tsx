/** Bước 1: ngày, tên file, bìa và template đang dùng. */
import { LayoutTemplate, RotateCcw, TriangleAlert } from 'lucide-react'
import { Link } from 'react-router-dom'
import {
  Badge,
  Card,
  ErrorNotice,
  Field,
  IconButton,
  Notice,
  Spinner,
  Switch,
} from '../../components/ui'
import { useTemplate } from '../../lib/queries'
import { ROLE_NAMES } from '../templates/roles'
import type { Draft } from './draft'
import type { UpdateDraft } from './useDraft'

function TemplateChip() {
  const template = useTemplate()
  const detail = template.data
  if (template.isPending) return <Spinner />
  if (!detail) return null
  const missing = detail.missing_roles.map((r) => ROLE_NAMES[r]).join(', ')

  return (
    <Link to="/templates" className="rounded-full">
      <Badge tone={missing ? 'warning' : 'neutral'} icon={missing ? TriangleAlert : LayoutTemplate}>
        {detail.template.name}
      </Badge>
    </Link>
  )
}

export function SessionStep({ draft, update }: { draft: Draft; update: UpdateDraft }) {
  const { options } = draft
  const template = useTemplate()

  return (
    <Card step={1} title="Buổi thờ phượng" actions={<TemplateChip />}>
      <div className="space-y-4">
        <ErrorNotice error={template.error} />
        {template.data === null && (
          <Notice tone="warning">
            Chưa có template.{' '}
            <Link to="/templates" className="font-semibold text-accent-fg underline">
              Tải file mẫu
            </Link>
          </Notice>
        )}
        <div className="grid gap-3 sm:grid-cols-[12rem_1fr]">
          <Field label="Ngày">
            <input
              type="date"
              className="field"
              value={draft.service_date}
              onChange={(e) => e.target.value && update({ service_date: e.target.value })}
            />
          </Field>
          <Field label="Tên file">
            <div className="flex gap-1.5">
              <input
                className="field"
                value={draft.file_name}
                onChange={(e) => update({ file_name: e.target.value, customFileName: true })}
              />
              {draft.customFileName && (
                <IconButton
                  label="Đặt tên tự động theo ngày"
                  icon={RotateCcw}
                  onClick={() => update({ customFileName: false })}
                />
              )}
            </div>
          </Field>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Switch
            label="Chữ trên bìa"
            hint="Tắt: giữ nguyên slide bìa của mẫu. Bật: ghi thêm tên và ngày."
            checked={options.cover_text}
            onChange={(cover_text) => update({ options: { ...options, cover_text } })}
          />
          {options.cover_text && (
            <input
              className="field max-w-xs"
              aria-label="Tên trên bìa"
              placeholder="Tên trên bìa"
              value={options.cover_title}
              onChange={(e) => update({ options: { ...options, cover_title: e.target.value } })}
            />
          )}
        </div>
      </div>
    </Card>
  )
}
