import { useQuery } from '@tanstack/react-query'
import { CircleCheck, Download, Images, RotateCw } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import {
  Badge,
  Button,
  Card,
  ErrorNotice,
  LinkButton,
  Spinner,
} from '../../components/ui'
import { api } from '../../lib/api'
import { base64ToBlob, PPTX_TYPE } from '../../lib/file'
import type { GeneratedDeck } from '../../lib/types'
import { ReportView } from './ReportView'

/** URL tạm để tải một Blob; được giải phóng khi không còn dùng. */
function useObjectUrl(blob: Blob): string | undefined {
  const [url, setUrl] = useState<string>()
  useEffect(() => {
    const next = URL.createObjectURL(blob)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [blob])
  return url
}

/** Lưới thumbnail do server render từ đúng file vừa tạo. */
function CheckImages({ deck, blob, generatedAt }: ResultProps & { blob: Blob }) {
  const render = useQuery({
    queryKey: ['render', generatedAt],
    queryFn: () => api.services.render(blob),
    staleTime: Infinity,
    gcTime: 0,
    retry: false,
  })

  return (
    <Card
      icon={Images}
      title="Ảnh kiểm tra"
      hint={deck.report.render_note}
      actions={
        render.isError && (
          <Button
            size="sm"
            icon={RotateCw}
            busy={render.isFetching}
            onClick={() => void render.refetch()}
          >
            Render lại
          </Button>
        )
      }
    >
      {render.isFetching && <Spinner label="Đang render…" />}
      <ErrorNotice error={render.error} />
      <div className="space-y-3">
        {render.data?.images_base64.map((image, i) => (
          <img
            key={i}
            src={`data:image/png;base64,${image}`}
            alt={`Lưới slide ${i + 1}`}
            className="w-full rounded-lg border border-line"
          />
        ))}
      </div>
    </Card>
  )
}

interface ResultProps {
  deck: GeneratedDeck
  generatedAt: number
}

/** Kết quả vừa tạo: nút tải, báo cáo và ảnh kiểm tra. Không phần nào được lưu lại. */
export function ResultView({ deck, generatedAt }: ResultProps) {
  const blob = useMemo(() => base64ToBlob(deck.content_base64, PPTX_TYPE), [deck])
  const url = useObjectUrl(blob)

  return (
    <div className="animate-enter space-y-4">
      <Card>
        <div className="flex flex-wrap items-center gap-4">
          <span className="flex size-12 items-center justify-center rounded-2xl bg-success/15 text-success">
            <CircleCheck className="size-6" aria-hidden />
          </span>
          <div className="min-w-0 flex-1 space-y-1">
            <h1 className="truncate text-lg font-semibold">{deck.file_name}</h1>
            <Badge tone="warning" hint="File không được lưu trên máy chủ.">
              Tải về trước khi rời trang
            </Badge>
          </div>
          {url && (
            <LinkButton href={url} download={deck.file_name} size="lg" icon={Download}>
              Tải .pptx
            </LinkButton>
          )}
        </div>
        <p className="mt-4 mb-4 border-t border-line pt-3 text-sm text-muted">
          {deck.report.next_step}
        </p>
        <ReportView report={deck.report} />
      </Card>
      {deck.can_render && (
        <CheckImages deck={deck} blob={blob} generatedAt={generatedAt} />
      )}
    </div>
  )
}
