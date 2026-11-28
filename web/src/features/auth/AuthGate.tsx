/** Chỉ hiển thị ứng dụng khi đã đăng nhập. */
import { RotateCw } from 'lucide-react'
import type { ReactNode } from 'react'
import { Button, ErrorNotice, Spinner } from '../../components/ui'
import { LoginPage } from './LoginPage'
import { useCurrentUser } from './useAuth'

export function AuthGate({ children }: { children: ReactNode }) {
  const user = useCurrentUser()

  if (user.data) return children
  if (user.data === null) return <LoginPage />
  return (
    <div className="mx-auto flex min-h-screen max-w-sm flex-col items-center justify-center gap-3 p-8">
      {user.isFetching ? <Spinner /> : <ErrorNotice error={user.error} />}
      {user.isError && (
        <Button icon={RotateCw} onClick={() => void user.refetch()}>
          Thử lại
        </Button>
      )}
    </div>
  )
}
