import {
    AlertTriangle,
    BarChart3,
    BookOpen,
    BotMessageSquare,
    BrainCircuit,
    FileText,
    LayoutDashboard,
    LogOut,
    Menu,
    Network,
    Settings,
    Ticket,
    X,
    type LucideIcon,
} from 'lucide-react'
import type { ChangeEvent, ReactNode } from 'react'
import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { organizationsApi } from '../api/organizations'
import { useWebSocket } from '../hooks/useWebSocket'
import { useAuthStore } from '../store/authStore'
import { NotificationBell } from './NotificationBell'

interface OrganizationContext {
  id: string
  name: string
  role: string
}

const navGroups: { label: string; items: { label: string; to: string; icon: LucideIcon }[] }[] = [
  {
    label: 'Main',
    items: [
      { label: 'Overview', to: '/dashboard', icon: LayoutDashboard },
      { label: 'Incidents', to: '/tickets', icon: Ticket },
      { label: 'AI Assistant', to: '/ai/conversation', icon: BotMessageSquare },
      { label: 'Knowledge base', to: '/knowledge', icon: BookOpen },
      { label: 'Incident clusters', to: '/incident-intelligence', icon: Network },
    ],
  },
  {
    label: 'Workspace',
    items: [
      { label: 'Analytics', to: '/analytics', icon: BarChart3 },
      { label: 'Major incidents', to: '/major-incidents', icon: AlertTriangle },
      { label: 'AI intelligence', to: '/ai', icon: BrainCircuit },
      { label: 'Documents', to: '/knowledge/upload', icon: FileText },
      { label: 'Users & settings', to: '/settings', icon: Settings },
    ],
  },
]

export function AppShell({ children }: { children: ReactNode }) {
  const navigate = useNavigate()
  const location = useLocation()
  const clearSession = useAuthStore((state) => state.clearSession)
  const refreshToken = useAuthStore((state) => state.refreshToken)
  const activeOrganizationId = useAuthStore((state) => state.activeOrganizationId)
  const setActiveOrganization = useAuthStore((state) => state.setActiveOrganization)
  const [organizations, setOrganizations] = useState<OrganizationContext[]>([])
  const [currentUser, setCurrentUser] = useState<{ name?: string; email?: string } | null>(null)
  const [mobileOpen, setMobileOpen] = useState(false)
  const { connected } = useWebSocket(activeOrganizationId)

  useEffect(() => {
    organizationsApi.currentUser().then((user) => {
      setCurrentUser({ name: user.name, email: user.email })
      setOrganizations(user.organizations || [])
    }).catch(() => {
      setOrganizations([{ id: 'demo', name: 'TriageStrand Demo', role: 'Full Access User' }])
      setCurrentUser({ name: 'Demo Administrator', email: 'demo-admin@triagestrand.local' })
    })
  }, [])

  useEffect(() => setMobileOpen(false), [location.pathname])

  const activeOrganization = organizations.find((organization) => organization.id === activeOrganizationId) || organizations[0]
  const role = 'Full Access User'
  const pathName = location.pathname.split('/').filter(Boolean)[0] || 'dashboard'
  const breadcrumb = pathName === 'ai' ? 'AI workspace' : pathName.charAt(0).toUpperCase() + pathName.slice(1).replace('-', ' ')

  function logout() {
    if (refreshToken) authApi.logout(refreshToken).catch(() => undefined)
    clearSession()
    window.dispatchEvent(new Event('incident-sense-auth-changed'))
    navigate('/login', { replace: true })
  }

  function switchOrganization(event: ChangeEvent<HTMLSelectElement>) {
    setActiveOrganization(event.target.value)
    window.location.reload()
  }

  const sidebar = (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-[224px] flex-col overflow-hidden border-r border-zinc-200 bg-white p-4 text-zinc-900 shadow-xl lg:shadow-none">
      <div className="flex items-center justify-between px-1">
        <Link to="/" className="flex items-center gap-2.5 text-[15px] font-bold">
          <span className="grid size-8 place-items-center rounded-md bg-zinc-900 text-sm text-white">T</span>
          TriageStrand
        </Link>
        <button type="button" onClick={() => setMobileOpen(false)} className="grid size-8 place-items-center rounded-lg text-zinc-500 lg:hidden" aria-label="Close navigation"><X size={16} strokeWidth={1.75} /></button>
      </div>

      {organizations.length > 0 && (
        <select value={activeOrganization?.id || ''} onChange={switchOrganization} className="mt-4 w-full rounded-md border border-zinc-200 bg-zinc-50 px-2.5 py-2 text-xs font-medium text-zinc-700 outline-none">
          {organizations.map((organization) => <option key={organization.id} value={organization.id}>{organization.name}</option>)}
        </select>
      )}

      <nav className="mt-5 min-h-0 flex-1 space-y-4 overflow-y-auto pr-1">
        {navGroups.map((group) => (
          <div key={group.label}>
            <div className="mb-1.5 px-3 text-[9px] font-bold uppercase tracking-[0.18em] text-slate-400">{group.label}</div>
            {group.items.map((item) => {
              const active = location.pathname === item.to || (item.to !== '/dashboard' && location.pathname.startsWith(item.to))
              const Icon = item.icon
              return (
                <Link key={item.to} to={item.to} className={`mt-0.5 flex items-center gap-2.5 rounded-md px-3 py-2 text-[13px] ${active ? 'bg-zinc-100 font-semibold text-zinc-950' : 'text-zinc-600 hover:bg-zinc-50 hover:text-zinc-950'}`}>
                  <Icon className="size-4 shrink-0 text-zinc-500" strokeWidth={1.75} aria-hidden="true" />
                  <span>{item.label}</span>
                </Link>
              )
            })}
          </div>
        ))}
      </nav>

      <div className="shrink-0 border-t border-zinc-200 pt-3">
        <div className="flex items-center gap-2 px-1">
          <span className="grid size-8 place-items-center rounded-md bg-zinc-900 text-xs font-semibold text-white">{(currentUser?.name || 'D').charAt(0)}</span>
          <span className="min-w-0 flex-1"><span className="block truncate text-xs font-semibold text-zinc-800">{currentUser?.name || 'Demo user'}</span><span className="block truncate text-[10px] text-zinc-400">{role}</span></span>
          <button type="button" onClick={logout} className="grid size-8 place-items-center rounded-md text-zinc-400 hover:bg-zinc-100 hover:text-rose-600" aria-label="Logout" title="Logout"><LogOut className="size-4" strokeWidth={1.75} /></button>
        </div>
      </div>
    </aside>
  )

  return (
    <div className="min-h-screen bg-[#FAFAFA] text-zinc-900">
      {mobileOpen && <button type="button" aria-label="Close navigation overlay" className="fixed inset-0 z-30 bg-slate-950/30 lg:hidden" onClick={() => setMobileOpen(false)} />}
      <div className={`${mobileOpen ? 'fixed z-40' : 'hidden'} lg:block`}>{sidebar}</div>

      <main className="min-h-screen lg:ml-[224px]">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur md:px-6">
          <div className="flex items-center gap-3">
            <button type="button" onClick={() => setMobileOpen(true)} className="grid size-9 place-items-center rounded-lg border border-zinc-200 lg:hidden" aria-label="Open navigation"><Menu size={16} strokeWidth={1.75} /></button>
            <div className="text-xs text-slate-400">Workspace / <span className="font-semibold text-slate-700">{breadcrumb}</span></div>
          </div>
          <div className="flex items-center gap-2">
            <span className={`hidden items-center gap-1.5 rounded-md border px-2 py-1.5 font-mono text-[10px] tabular-nums sm:flex ${connected ? 'border-emerald-200 bg-emerald-50 text-emerald-700' : 'border-amber-200 bg-amber-50 text-amber-700'}`}><span className={`size-1.5 rounded-full ${connected ? 'bg-emerald-500' : 'bg-amber-500'}`}/>{connected ? 'WS LIVE' : 'WS RETRY'}</span>
            <Link to="/tickets" className="hidden h-9 items-center rounded-md bg-zinc-900 px-3 text-xs font-semibold text-white hover:bg-zinc-800 sm:flex">+ New incident</Link>
            <NotificationBell />
          </div>
        </header>
        {children}
      </main>
    </div>
  )
}
