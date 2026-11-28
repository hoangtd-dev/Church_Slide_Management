import { LayoutTemplate, LogOut, Music, WandSparkles } from 'lucide-react'
import { NavLink, Navigate, Route, Routes } from 'react-router-dom'
import { Brand } from './components/Brand'
import { cx, IconButton, Tooltip } from './components/ui'
import { useLogout } from './features/auth/useAuth'
import { CreateServicePage } from './features/service/CreateServicePage'
import { SongLibraryPage } from './features/songs/SongLibraryPage'
import { StorageWarning } from './features/songs/StorageStatus'
import { TemplatesPage } from './features/templates/TemplatesPage'

const PAGES = [
  { path: '/', label: 'Tạo slide', icon: WandSparkles, element: <CreateServicePage /> },
  { path: '/songs', label: 'Bài hát', icon: Music, element: <SongLibraryPage /> },
  { path: '/templates', label: 'Template', icon: LayoutTemplate, element: <TemplatesPage /> },
]

export function App() {
  const logout = useLogout()

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-line bg-canvas/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center gap-4 px-4">
          <Brand compact />
          <nav className="mx-auto flex gap-1 rounded-xl border border-line bg-panel p-1">
            {PAGES.map(({ path, label, icon: Icon }) => (
              <Tooltip key={path} content={<span className="sm:hidden">{label}</span>}>
                <NavLink
                  to={path}
                  end
                  aria-label={label}
                  className={({ isActive }) =>
                    cx(
                      'flex h-9 items-center gap-2 rounded-lg px-3.5 text-sm font-medium transition',
                      isActive
                        ? 'bg-accent text-white shadow-glow'
                        : 'text-muted hover:bg-hover hover:text-fg',
                    )
                  }
                >
                  <Icon className="size-4" aria-hidden />
                  <span className="hidden sm:inline">{label}</span>
                </NavLink>
              </Tooltip>
            ))}
          </nav>
          <IconButton
            label="Đăng xuất"
            icon={LogOut}
            busy={logout.isPending}
            onClick={() => logout.mutate()}
          />
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6">
        <StorageWarning />
        <Routes>
          {PAGES.map((page) => (
            <Route key={page.path} path={page.path} element={page.element} />
          ))}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  )
}
