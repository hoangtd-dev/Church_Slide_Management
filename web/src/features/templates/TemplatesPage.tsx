/** Template duy nhất: tải file mẫu (thay bản cũ) và chỉnh ánh xạ vai trò slide. */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Check, LayoutTemplate, TriangleAlert, WandSparkles } from 'lucide-react'
import { useState } from 'react'
import {
  Badge,
  Button,
  Card,
  ErrorNotice,
  FileDrop,
  IconButton,
  InfoTip,
  PageHeader,
  Spinner,
  useConfirm,
} from '../../components/ui'
import { api } from '../../lib/api'
import { queryKeys, useTemplate } from '../../lib/queries'
import type { SlideRole, TemplateDetail } from '../../lib/types'
import { RoleCard } from './RoleCard'
import { ROLE_NAMES } from './roles'

/** Ghi kết quả mới vào cache và buộc xem trước tính lại. */
function useTemplateMutation<T>(mutationFn: (input: T) => Promise<TemplateDetail>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: (detail) => {
      client.setQueryData(queryKeys.template, detail)
      void client.invalidateQueries({ queryKey: ['preview'] })
      void client.invalidateQueries({ queryKey: ['song-preview'] })
    },
  })
}

function RoleMapping({ detail }: { detail: TemplateDetail }) {
  const { template, missing_roles } = detail
  const [roles, setRoles] = useState(template.analysis.role_map)
  const save = useTemplateMutation(() => api.template.saveRoles(roles))
  const reanalyze = useTemplateMutation(async () => {
    const next = await api.template.reanalyze()
    setRoles(next.template.analysis.role_map)
    return next
  })
  const names = Object.keys(ROLE_NAMES) as SlideRole[]
  const changed = names.some((role) => roles[role] !== template.analysis.role_map[role])

  return (
    <Card
      icon={LayoutTemplate}
      title={template.name}
      badge={
        missing_roles.length ? (
          <Badge
            tone="error"
            icon={TriangleAlert}
            hint={`Chưa dùng được: ${missing_roles.map((r) => ROLE_NAMES[r]).join(', ')}.\nChọn slide khác có ô chữ phù hợp rồi lưu.`}
          >
            Thiếu {missing_roles.length} vai trò
          </Badge>
        ) : (
          <Badge tone="success" icon={Check}>
            Đủ vai trò
          </Badge>
        )
      }
      actions={
        <>
          <IconButton
            label="Đoán lại tự động"
            icon={WandSparkles}
            busy={reanalyze.isPending}
            onClick={() => reanalyze.mutate(undefined)}
          />
          <Button
            variant="primary"
            size="sm"
            icon={Check}
            disabled={!changed}
            busy={save.isPending}
            onClick={() => save.mutate(undefined)}
          >
            Lưu
          </Button>
        </>
      }
    >
      <div className="space-y-3">
        <p className="flex items-center gap-1.5 text-xs text-muted">
          {template.analysis.slides.length} slide mẫu
          <InfoTip text="Mỗi vai trò dùng một slide của file mẫu làm khuôn. Đổi nếu app đoán sai." />
        </p>
        <ErrorNotice error={save.error ?? reanalyze.error} />
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {names.map((role) => (
            <RoleCard
              key={role}
              role={role}
              detail={detail}
              value={roles[role]}
              onChange={(slide) => setRoles({ ...roles, [role]: slide })}
            />
          ))}
        </div>
      </div>
    </Card>
  )
}

export function TemplatesPage() {
  const template = useTemplate()
  const upload = useTemplateMutation(api.template.replace)
  const [confirm, confirmDialog] = useConfirm()
  const detail = template.data

  const choose = (file: File) => {
    if (!detail) return upload.mutate(file)
    confirm({
      title: 'Thay template?',
      message: `“${file.name}” sẽ thay cho “${detail.template.name}”. File cũ bị xóa.`,
      action: 'Thay',
      onConfirm: () => upload.mutate(file),
    })
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Template" />
      <FileDrop
        label={detail ? 'Kéo thả hoặc chọn file .pptx để thay' : 'Kéo thả hoặc chọn file mẫu .pptx'}
        accept=".pptx"
        busy={upload.isPending || template.isPending}
        onFile={choose}
      />
      {(template.isPending || upload.isPending) && (
        <Spinner label={upload.isPending ? 'Đang phân tích…' : undefined} />
      )}
      <ErrorNotice error={upload.error ?? template.error} />
      {detail && <RoleMapping key={detail.template.version} detail={detail} />}
      {confirmDialog}
    </div>
  )
}
