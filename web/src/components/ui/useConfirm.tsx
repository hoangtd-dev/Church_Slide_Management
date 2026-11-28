/** Hộp xác nhận cùng giao diện với app (thay cho window.confirm). */
import { useCallback, useState } from 'react'
import { Button } from './Button'
import { Modal } from './Modal'

interface Request {
  title: string
  message?: string
  action: string
  onConfirm: () => void
}

export function useConfirm() {
  const [request, setRequest] = useState<Request | null>(null)
  const close = useCallback(() => setRequest(null), [])

  const dialog = request && (
    <Modal title={request.title} size="sm" onClose={close}>
      {request.message && <p className="mb-5 text-sm text-muted">{request.message}</p>}
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={close}>
          Hủy
        </Button>
        <Button
          variant="primary"
          autoFocus
          onClick={() => {
            request.onConfirm()
            close()
          }}
        >
          {request.action}
        </Button>
      </div>
    </Modal>
  )

  return [setRequest, dialog] as const
}
