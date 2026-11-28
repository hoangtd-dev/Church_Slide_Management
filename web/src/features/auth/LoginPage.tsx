import { Eye, EyeOff, Lock, LogIn, User } from 'lucide-react'
import { useState } from 'react'
import { Brand } from '../../components/Brand'
import { Button, ErrorNotice, IconButton, IconInput } from '../../components/ui'
import { useLogin } from './useAuth'

export function LoginPage() {
  const login = useLogin()
  const [visible, setVisible] = useState(false)

  return (
    <main className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm animate-enter space-y-8">
        <Brand />
        <form
          className="space-y-3 rounded-2xl border border-line bg-panel/90 p-6 shadow-pop"
          onSubmit={(e) => {
            e.preventDefault()
            const form = new FormData(e.currentTarget)
            login.mutate({
              username: String(form.get('username')),
              password: String(form.get('password')),
            })
          }}
        >
          <IconInput
            icon={User}
            name="username"
            aria-label="Tên đăng nhập"
            placeholder="Tên đăng nhập"
            autoComplete="username"
            required
            autoFocus
          />
          <div className="flex gap-1.5">
            <IconInput
              icon={Lock}
              name="password"
              type={visible ? 'text' : 'password'}
              aria-label="Mật khẩu"
              placeholder="Mật khẩu"
              autoComplete="current-password"
              required
            />
            <IconButton
              label={visible ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
              icon={visible ? EyeOff : Eye}
              onClick={() => setVisible(!visible)}
            />
          </div>
          <ErrorNotice error={login.error} />
          <Button
            type="submit"
            variant="primary"
            size="lg"
            icon={LogIn}
            className="w-full"
            busy={login.isPending}
          >
            Đăng nhập
          </Button>
        </form>
      </div>
    </main>
  )
}
