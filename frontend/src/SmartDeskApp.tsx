import type { FormEvent, ReactNode } from 'react';
import { useEffect, useState } from 'react';
import { Link, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { AnalyticsPage, IncidentsPage, KnowledgeUploadPage, MajorIncidentsPage, SettingsPage } from './AdvancedPages';
import { apiClient } from './api/client';

interface Organization { id: string; name: string; role: string }
interface Ticket { id: string; display_id: string; title: string; status: string; priority: string; description?: string }

function AuthScreen() {
  const navigate = useNavigate()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setLoading(true)
    const form = new FormData(event.currentTarget)
    try {
      if (mode === 'register') {
        await apiClient.post('/auth/register/', { name: form.get('name'), organization_name: form.get('organization'), email: form.get('email'), password: form.get('password') })
      }
      const response = await apiClient.post('/auth/login/', { username: form.get('email'), password: form.get('password') })
      localStorage.setItem('smartdesk_access_token', response.data.access)
      localStorage.setItem('smartdesk_refresh_token', response.data.refresh)

      try {
        const organizations = await apiClient.get('/organizations/')
        if (organizations.data?.length) {
          localStorage.setItem('smartdesk_organization', organizations.data[0].id)
        }
      } catch {
        localStorage.removeItem('smartdesk_organization')
      }

      window.dispatchEvent(new Event('smartdesk-auth-changed'))
      navigate('/dashboard')
    } catch (err: any) {
      setError(err?.response?.data?.detail || 'Unable to authenticate.')
    } finally {
      setLoading(false)
    }
  }

  return <main className="min-h-screen bg-[radial-gradient(circle_at_top,#16304c,#08111f_55%,#050a12)] text-slate-100 grid lg:grid-cols-[1.1fr_.9fr]">
    <section className="hidden lg:flex flex-col justify-between p-12 border-r border-white/5">
      <div className="text-xl font-semibold flex items-center gap-3"><span className="grid size-9 place-items-center rounded-xl bg-cyan-400 text-slate-950 font-black">T</span>TriageStrand</div>
      <div className="max-w-xl"><div className="text-cyan-300 text-sm font-medium mb-4">AI-native incident management</div><h1 className="text-6xl font-semibold leading-[1.05] tracking-tight">Understand incidents. Predict risk. Resolve faster.</h1><p className="mt-6 text-xl text-slate-300">Contextual intelligence for every ticket, grounded in your organization's private knowledge.</p></div>
      <div className="text-sm text-slate-500">Tenant-isolated · Evidence-based · Human-approved</div>
    </section>
    <section className="grid place-items-center p-6"><form onSubmit={submit} className="w-full max-w-md rounded-3xl border border-white/10 bg-slate-950/70 p-8 shadow-2xl backdrop-blur">
      <h2 className="text-3xl font-semibold">{mode === 'login' ? 'Welcome back' : 'Create your workspace'}</h2><p className="mt-2 text-slate-400">{mode === 'login' ? 'Sign in to your support workspace.' : 'Create an organization and initial administrator.'}</p>
      {mode === 'register' && <><label className="block mt-6 text-sm text-slate-300">Full name<input name="name" required className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900/70 px-4 py-3 outline-none" /></label><label className="block mt-4 text-sm text-slate-300">Organization<input name="organization" required className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900/70 px-4 py-3 outline-none" /></label></>}
      <label className="block mt-6 text-sm text-slate-300">Work email<input name="email" type="email" required className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900/70 px-4 py-3 outline-none" /></label>
      <label className="block mt-4 text-sm text-slate-300">Password<input name="password" type="password" required minLength={8} className="mt-2 w-full rounded-xl border border-slate-700 bg-slate-900/70 px-4 py-3 outline-none" /></label>
      {error && <div className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
      <button disabled={loading} className="mt-6 w-full rounded-xl bg-cyan-400 px-4 py-3 font-semibold text-slate-950 disabled:opacity-60">{loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create workspace'}</button>
      <button type="button" onClick={async () => { const email = (new FormData(document.querySelector('form') as HTMLFormElement).get('email') as string) || ''; await apiClient.post('/auth/password-reset/request/', { email }); setError('If the account exists, password reset instructions are available.'); }} className="mt-3 text-sm text-cyan-300">Forgot password?</button>
      <button type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')} className="mt-4 w-full text-sm text-slate-400">{mode === 'login' ? 'New to TriageStrand? Create an organization' : 'Already have an account? Sign in'}</button>
    </form></section>
  </main>
}

function PageHeader({ eyebrow, title, action }: { eyebrow: string; title: string; action?: ReactNode }) {
  return <header className="border-b border-slate-200 bg-white px-8 py-6 flex items-center justify-between"><div><div className="text-xs font-semibold uppercase tracking-widest text-cyan-700">{eyebrow}</div><h1 className="mt-1 text-2xl font-semibold">{title}</h1></div>{action}</header>
}

function Dashboard() {
  const [stats, setStats] = useState<any>({})
  const [tickets, setTickets] = useState<Ticket[]>([])
  useEffect(() => {
    apiClient.get('/analytics/overview/').then((response) => setStats(response.data)).catch(() => undefined)
    apiClient.get('/tickets/?ordering=-created_at').then((response) => setTickets(response.data.results || response.data)).catch(() => undefined)
  }, [])
  const cards = [['Total incidents', stats.total_incidents ?? '—'], ['Open incidents', stats.open_incidents ?? '—'], ['Resolved', stats.resolved_incidents ?? '—'], ['High priority', stats.high_priority_incidents ?? '—']]
  return <><PageHeader eyebrow="Operations" title="Incident overview" action={<Link to="/tickets" className="rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white">View incidents</Link>} /><div className="p-8"><div className="grid grid-cols-2 xl:grid-cols-4 gap-4">{cards.map(([label, value]) => <article key={String(label)} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-sm text-slate-500">{label}</div><div className="mt-2 text-3xl font-semibold">{value}</div></article>)}</div><section className="mt-6 rounded-2xl border border-slate-200 bg-white"><div className="border-b border-slate-200 px-5 py-4 font-semibold">Recent incidents</div>{tickets.slice(0, 8).map((ticket) => <Link key={ticket.id} to={`/tickets/${ticket.id}`} className="grid grid-cols-[1fr_120px_100px] items-center border-b border-slate-100 px-5 py-4 text-sm last:border-0"><span><b>{ticket.display_id}</b> · {ticket.title}</span><span className="capitalize text-slate-500">{ticket.status.replace('_', ' ')}</span><span className="capitalize font-medium">{ticket.priority}</span></Link>)}</section></div></>
}

function Tickets() {
  const [tickets, setTickets] = useState<Ticket[]>([])
  const [showForm, setShowForm] = useState(false)
  const [error, setError] = useState('')
  async function load() { try { const response = await apiClient.get('/tickets/?ordering=-created_at'); setTickets(response.data.results || response.data) } catch (err: any) { setError(err?.response?.data?.detail || 'Unable to load incidents.') } }
  useEffect(() => { load() }, [])
  async function createTicket(event: FormEvent<HTMLFormElement>) { event.preventDefault(); const form = new FormData(event.currentTarget); try { await apiClient.post('/tickets/', { title: form.get('title'), description: form.get('description'), priority: form.get('priority') || 'medium', category: form.get('category') || 'General' }); setShowForm(false); load() } catch (err: any) { setError(err?.response?.data?.detail || 'Unable to create incident.') } }
  return <><PageHeader eyebrow="Incident management" title="Tickets" action={<button onClick={() => setShowForm(true)} className="rounded-xl bg-cyan-600 px-4 py-2.5 text-sm font-semibold text-white">Create incident</button>} /><div className="p-8">{showForm && <form onSubmit={createTicket} className="mb-6 rounded-2xl border border-slate-200 bg-white p-5"><div className="grid md:grid-cols-2 gap-4"><input name="title" required placeholder="Incident title" className="rounded-xl border border-slate-300 px-4 py-3" /><input name="category" placeholder="Category" className="rounded-xl border border-slate-300 px-4 py-3" /><textarea name="description" required placeholder="Describe symptoms, errors and affected services" className="md:col-span-2 min-h-28 rounded-xl border border-slate-300 px-4 py-3" /><select name="priority" className="rounded-xl border border-slate-300 px-4 py-3"><option value="medium">Medium</option><option value="low">Low</option><option value="high">High</option><option value="urgent">Urgent</option></select><button className="rounded-xl bg-slate-950 px-4 py-3 font-semibold text-white">Submit incident</button></div></form>}{error && <div className="mb-4 text-rose-600">{error}</div>}<section className="rounded-2xl border border-slate-200 bg-white overflow-hidden"><div className="grid grid-cols-[1fr_120px_100px] px-5 py-3 text-xs font-semibold uppercase tracking-wider text-slate-400"><span>Incident</span><span>Status</span><span>Priority</span></div>{tickets.map((ticket) => <Link key={ticket.id} to={`/tickets/${ticket.id}`} className="grid grid-cols-[1fr_120px_100px] items-center border-t border-slate-100 px-5 py-4"><span><b className="text-cyan-700">{ticket.display_id}</b><span className="ml-3">{ticket.title}</span></span><span className="text-sm capitalize">{ticket.status.replace('_', ' ')}</span><span className="text-sm capitalize">{ticket.priority}</span></Link>)}</section></div></>
}

function TicketDetails() {
  const [ticket, setTicket] = useState<Ticket | null>(null)
  const [comment, setComment] = useState('')
  const [analysis, setAnalysis] = useState<any>(null)
  const [error, setError] = useState('')
  const id = window.location.pathname.split('/').pop()
  useEffect(() => { apiClient.get(`/tickets/${id}/`).then((response) => setTicket(response.data)).catch(() => undefined) }, [id])
  async function classify() { if (!ticket) return; try { const response = await apiClient.post('/ai/classify/', { ticket_id: ticket.id }); setAnalysis(response.data) } catch (err: any) { setError(err?.response?.data?.detail || 'AI analysis unavailable.') } }
  async function analyzeRca() { if (!ticket) return; try { const response = await apiClient.post('/ai/analyze/', { ticket_id: ticket.id }); setAnalysis({ ...(analysis || {}), rca: response.data }) } catch (err: any) { setError(err?.response?.data?.detail || 'RCA unavailable.') } }
  async function similarTickets() { if (!ticket) return; try { const response = await apiClient.get(`/ai/similar/${ticket.id}/`); setAnalysis({ ...(analysis || {}), similar: response.data }) } catch (err: any) { setError(err?.response?.data?.detail || 'Similar ticket search unavailable.') } }
  async function generateReply() { if (!ticket) return; try { const response = await apiClient.post('/ai/reply/', { ticket_id: ticket.id, tone: 'professional' }); setAnalysis({ ...(analysis || {}), reply: response.data }) } catch (err: any) { setError(err?.response?.data?.detail || 'Reply generation unavailable.') } }
  async function addComment(event: FormEvent) { event.preventDefault(); await apiClient.post(`/tickets/${id}/comments/`, { body: comment }); setComment('') }
  return <><PageHeader eyebrow="Ticket detail" title={ticket?.display_id || 'Incident'} /><div className="grid lg:grid-cols-[1fr_380px] gap-6 p-8"><section className="rounded-2xl border border-slate-200 bg-white p-6"><h2 className="text-2xl font-semibold">{ticket?.title}</h2><p className="mt-4 text-slate-600">{ticket?.description}</p><form onSubmit={addComment} className="mt-8"><textarea value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Add a public reply or internal note..." className="min-h-24 w-full rounded-xl border border-slate-300 px-4 py-3" /><button className="mt-3 rounded-xl bg-slate-950 px-4 py-2.5 text-sm font-semibold text-white">Add comment</button></form></section><aside className="rounded-2xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><h3 className="font-semibold">AI Agent Assist</h3><span className="text-xs rounded-full bg-cyan-50 px-2 py-1 text-cyan-700">Advisory</span></div><button onClick={classify} className="mt-4 w-full rounded-xl border border-cyan-200 bg-cyan-50 px-4 py-3 text-sm font-semibold text-cyan-800">Analyze incident</button><button onClick={analyzeRca} className="mt-2 w-full rounded-xl border border-violet-200 bg-violet-50 px-4 py-3 text-sm font-semibold text-violet-800">Generate RCA</button>
      <button onClick={similarTickets} className="mt-2 w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-700">Find similar incidents</button>
      <button onClick={generateReply} className="mt-2 w-full rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-semibold text-emerald-800">Draft reply</button>{error && <p className="mt-4 text-sm text-rose-600">{error}</p>}{analysis ? <div className="mt-4 rounded-xl bg-slate-50 p-4 text-sm"><div><b>Category:</b> {analysis.category}</div><div className="mt-2"><b>Priority:</b> {analysis.priority}</div><div className="mt-2"><b>Reasoning:</b> {analysis.reasoning}</div></div> : <p className="mt-4 text-sm text-slate-500">Gemini recommendations, RCA and evidence will appear here.</p>}<div className="mt-6 pt-4 border-t border-slate-200"><div className="text-sm font-medium text-slate-700">Similar tickets</div>{analysis?.similar?.length ? <ul className="mt-2 space-y-2 text-sm text-slate-600">{analysis.similar.map((ticket: any) => <li key={ticket.id} className="flex justify-between gap-4 rounded-xl p-4 hover:bg-slate-100"><div className="flex-1"><Link to={`/tickets/${ticket.id}`} className="font-medium text-cyan-600 hover:underline">{ticket.display_id}</Link> · {ticket.title}</div><div className="whitespace-nowrap">{ticket.created_at}</div></li>)} </ul> : <p className="mt-2 text-slate-500">No similar tickets found.</p>}</div><div className="mt-4 pt-4 border-t border-slate-200"><div className="text-sm font-medium text-slate-700">AI-generated reply</div>{analysis?.reply ? <div className="mt-2 rounded-xl bg-slate-100 p-4 text-sm text-slate-700">{analysis.reply}</div> : <p className="mt-2 text-slate-500">No reply generated yet.</p>}</div><div className="mt-4 pt-4 border-t border-slate-200"><div className="text-sm font-medium text-slate-700">RCA</div>{analysis?.rca ? <div className="mt-2 rounded-xl bg-slate-100 p-4 text-sm text-slate-700">{analysis.rca}</div> : <p className="mt-2 text-slate-500">No RCA available.</p>}</div></aside></div></>
}

function Knowledge() {
  const [documents, setDocuments] = useState<any[]>([])
  const [title, setTitle] = useState('')
  useEffect(() => { apiClient.get('/knowledge/documents/').then((response) => setDocuments(response.data.results || response.data)).catch(() => undefined) }, [])
  async function createDocument(event: FormEvent) { event.preventDefault(); await apiClient.post('/knowledge/documents/', { title, description: 'Tenant knowledge document' }); setTitle(''); const response = await apiClient.get('/knowledge/documents/'); setDocuments(response.data.results || response.data) }
  return <><PageHeader eyebrow="Knowledge and RAG" title="Knowledge base" /><div className="p-8"><form onSubmit={createDocument} className="mb-6 flex gap-3"><input value={title} onChange={(event) => setTitle(event.target.value)} required placeholder="Document title" className="flex-1 rounded-xl border border-slate-300 bg-white px-4 py-3" /><button className="rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white">Add document</button></form><div className="grid md:grid-cols-3 gap-4">{documents.map((document) => <article key={document.id} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs text-cyan-700">{document.processing_status}</div><h3 className="mt-2 font-semibold">{document.title}</h3></article>)}</div></div></>
}

function AIPage() {
  const [description, setDescription] = useState('')
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState('')
  async function analyze(event: FormEvent) { event.preventDefault(); setError(''); try { const response = await apiClient.post('/ai/classify/', { description }); setResult(response.data) } catch (err: any) { setError(err?.response?.data?.detail || 'AI analysis unavailable.') } }
  return <><PageHeader eyebrow="AI intelligence" title="Incident understanding" /><div className="grid md:grid-cols-2 gap-6 p-8"><form onSubmit={analyze} className="rounded-2xl border border-slate-200 bg-white p-6"><label className="text-sm font-semibold">Describe the incident</label><textarea value={description} onChange={(event) => setDescription(event.target.value)} required className="mt-3 min-h-44 w-full rounded-xl border border-slate-300 px-4 py-3" /><button className="mt-4 rounded-xl bg-cyan-600 px-5 py-3 font-semibold text-white">Analyze with Gemini</button></form><section className="rounded-2xl border border-slate-200 bg-slate-950 p-6 text-white"><h2 className="font-semibold">Structured analysis</h2>{error && <p className="mt-4 text-rose-300">{error}</p>}{result ? <pre className="mt-4 overflow-auto text-sm text-cyan-200">{JSON.stringify(result, null, 2)}</pre> : <p className="mt-4 text-slate-400">No analysis yet.</p>}</section></div></>
}

function Shell() {
  const navigate = useNavigate()
  const [organizations, setOrganizations] = useState<Organization[]>([])
  const [active, setActive] = useState(localStorage.getItem('smartdesk_organization') || '')
  useEffect(() => { apiClient.get('/organizations/').then((response) => { setOrganizations(response.data); if (!active && response.data.length) { setActive(response.data[0].id); localStorage.setItem('smartdesk_organization', response.data[0].id) } }).catch(() => undefined) }, [])
  function logout() {
    const refreshToken = localStorage.getItem('smartdesk_refresh_token')
    if (refreshToken) apiClient.post('/auth/logout/', { refresh: refreshToken }).catch(() => undefined)
    localStorage.removeItem('smartdesk_access_token')
    localStorage.removeItem('smartdesk_refresh_token')
    localStorage.removeItem('smartdesk_organization')
    window.dispatchEvent(new Event('smartdesk-auth-changed'))
    navigate('/login')
  }
  return (
    <div className="min-h-screen bg-slate-100 text-slate-900">
      <aside className="fixed inset-y-0 left-0 w-64 bg-slate-950 text-white p-5 flex flex-col">
        <div className="flex items-center gap-3 px-2 py-2 text-lg font-semibold"><span className="grid size-9 place-items-center rounded-xl bg-cyan-400 text-slate-950">T</span>TriageStrand</div>
        <nav className="mt-8 space-y-1">
          <Link className="block rounded-xl px-3 py-2.5 bg-white/10 text-cyan-300" to="/dashboard">Overview</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/tickets">Incidents</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/knowledge">Knowledge</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/knowledge/upload">Documents</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/ai">AI intelligence</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/incident-intelligence">Clusters</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/major-incidents">Major incidents</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/analytics">Analytics</Link>
          <Link className="block rounded-xl px-3 py-2.5 text-slate-300 hover:bg-white/5" to="/settings">Users & settings</Link>
        </nav>
        {organizations.length > 1 && <select value={active} onChange={(event) => { setActive(event.target.value); localStorage.setItem('smartdesk_organization', event.target.value) }} className="mt-6 rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-sm">{organizations.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>}
        <button onClick={logout} className="mt-auto rounded-xl border border-white/10 px-3 py-2 text-sm text-slate-300">Sign out</button>
      </aside>
      <main className="ml-64 min-h-screen">
        <Routes>
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="tickets" element={<Tickets />} />
          <Route path="tickets/:id" element={<TicketDetails />} />
          <Route path="knowledge" element={<Knowledge />} />
          <Route path="knowledge/upload" element={<KnowledgeUploadPage />} />
          <Route path="ai" element={<AIPage />} />
          <Route path="incident-intelligence" element={<IncidentsPage />} />
          <Route path="major-incidents" element={<MajorIncidentsPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="dashboard" replace />} />
        </Routes>
      </main>
    </div>
  )
}
export default function SmartDeskApp() {
  const [authenticated, setAuthenticated] = useState(Boolean(localStorage.getItem('smartdesk_access_token')))

  useEffect(() => {
    const syncAuth = () => setAuthenticated(Boolean(localStorage.getItem('smartdesk_access_token')))
    window.addEventListener('smartdesk-auth-changed', syncAuth)
    window.addEventListener('storage', syncAuth)
    return () => {
      window.removeEventListener('smartdesk-auth-changed', syncAuth)
      window.removeEventListener('storage', syncAuth)
    }
  }, [])

  return <Routes>
    <Route path="/login" element={authenticated ? <Navigate to="/dashboard" replace /> : <AuthScreen />} />
    <Route path="/*" element={authenticated ? <Shell /> : <Navigate to="/login" replace />} />
  </Routes>
}
