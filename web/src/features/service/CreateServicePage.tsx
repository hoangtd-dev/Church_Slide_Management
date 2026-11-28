/** Màn hình tạo slide: wizard một trang, các bước 1→4, xem trước và tạo file. */
import { keepPreviousData, useMutation, useQuery } from '@tanstack/react-query'
import { ArrowLeft, Plus, RotateCcw } from 'lucide-react'
import { useMemo } from 'react'
import { Badge, Button, IconButton, PageHeader, useConfirm } from '../../components/ui'
import { api, ApiError } from '../../lib/api'
import { useDebounced } from '../../lib/hooks'
import { displayDate } from '../../lib/date'
import { useSongs, useTemplate } from '../../lib/queries'
import { draftBlockers, toConfig, type Draft } from './draft'
import { ReadingStep } from './ReadingStep'
import { ResultView } from './ResultView'
import { SermonStep } from './SermonStep'
import { SessionStep } from './SessionStep'
import { SlidesPanel } from './SlidesPanel'
import { SongsStep } from './SongsStep'
import { SummaryPanel } from './SummaryPanel'
import { useDraft } from './useDraft'

export function CreateServicePage() {
  const { draft, update, reset, restore } = useDraft()
  const [confirm, confirmDialog] = useConfirm()
  const template = useTemplate()
  const templateVersion = template.data?.template.version

  // Lời bài hát hoặc template đổi thì xem trước phải tính lại.
  const songsVersion = useSongs().dataUpdatedAt
  const config = useMemo(() => toConfig(draft), [draft])
  const configKey = JSON.stringify(config)
  const debouncedKey = useDebounced(configKey)
  const preview = useQuery({
    queryKey: ['preview', debouncedKey, songsVersion, templateVersion],
    queryFn: ({ signal }) => api.services.preview(JSON.parse(debouncedKey), signal),
    enabled: !!templateVersion,
    placeholderData: keepPreviousData,
    retry: false,
  })

  // File vừa tạo chỉ tồn tại ở đây; rời trang là mất.
  const generate = useMutation({
    mutationFn: (source: Draft) => api.services.generate(toConfig(source)),
    onSuccess: () => {
      // Tạo xong là biểu mẫu trống cho lần sau.
      reset()
      window.scrollTo({ top: 0 })
    },
  })

  if (generate.data) {
    /** Lấy lại đúng các lựa chọn đã dùng để tạo file, khi cần sửa. */
    const edit = () => {
      restore(generate.variables)
      generate.reset()
    }
    return (
      <div className="space-y-4">
        <div className="flex flex-wrap justify-between gap-2">
          <Button variant="ghost" icon={ArrowLeft} onClick={edit}>
            Sửa lại
          </Button>
          <Button icon={Plus} onClick={() => generate.reset()}>
            Tạo slide mới
          </Button>
        </div>
        <ResultView deck={generate.data} generatedAt={generate.submittedAt} />
      </div>
    )
  }

  const generateError = generate.error
  const detailed =
    generateError instanceof ApiError && generateError.issues.length
      ? new Error(generateError.issues.map((i) => i.message).join(' '))
      : generateError

  return (
    <div className="space-y-4 pb-20 lg:pb-0">
      <PageHeader
        title="Tạo slide"
        badge={<Badge tone="accent">{displayDate(draft.service_date)}</Badge>}
        actions={
          <IconButton
            label="Làm lại từ đầu"
            icon={RotateCcw}
            variant="danger"
            onClick={() =>
              confirm({
                title: 'Làm lại từ đầu?',
                message: 'Mọi lựa chọn đang làm sẽ bị xóa.',
                action: 'Làm lại',
                onConfirm: reset,
              })
            }
          />
        }
      />
      {confirmDialog}
      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 space-y-4">
          <SessionStep draft={draft} update={update} />
          <SongsStep choices={draft.songs} preview={preview.data} update={update} />
          <ReadingStep value={draft.part2} preview={preview.data} update={update} />
          <SermonStep passages={draft.part3} preview={preview.data} update={update} />
          {preview.data && (
            <SlidesPanel preview={preview.data} overrides={draft.overrides} update={update} />
          )}
        </div>
        <aside className="lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:overflow-y-auto">
          <SummaryPanel
            preview={preview.data}
            previewError={preview.error}
            isUpdating={preview.isFetching || configKey !== debouncedKey}
            blockers={[
              ...(template.data === null ? ['Chưa có template.'] : []),
              ...draftBlockers(draft),
            ]}
            generateError={detailed}
            isGenerating={generate.isPending}
            onGenerate={() => generate.mutate(draft)}
          />
        </aside>
      </div>
    </div>
  )
}
