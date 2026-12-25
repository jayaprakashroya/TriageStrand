import type { FormEvent } from 'react';
import { useEffect, useState } from 'react';
import { apiClient } from './api/client';

function Header({ eyebrow, title }: { eyebrow: string; title: string }) {
  return <header className="border-b border-slate-200 bg-white px-8 py-6"><div className="text-xs font-semibold uppercase tracking-widest text-cyan-700">{eyebrow}</div><h1 className="mt-1 text-2xl font-semibold text-slate-900">{title}</h1></header>
}

export function IncidentsPage() {
  const demoClusters = [
    { id: 'demo-cluster-1', title: 'Database connection pool exhaustion', category: 'Database', ticket_count: 8, risk_level: 'high', status: 'active', affected_services: ['Finance Reporting', 'Payroll'] },
    { id: 'demo-cluster-2', title: 'VPN authentication timeouts', category: 'Network', ticket_count: 5, risk_level: 'medium', status: 'monitoring', affected_services: ['Company VPN', 'Azure AD'] },
    { id: 'demo-cluster-3', title: 'Third-floor printer discovery failures', category: 'Endpoint', ticket_count: 3, risk_level: 'low', status: 'resolved', affected_services: ['Printing', 'Campus North'] },
  ]
  const [clusters, setClusters] = useState<any[]>(demoClusters)
  const [category, setCategory] = useState('Network')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  async function load() { setLoading(true); try { const response = await apiClient.get('/incidents/clusters/'); const data = Array.isArray(response.data) ? response.data : response.data.results; if (data?.length) setClusters(data) } catch (err: any) { setError(err?.response?.data?.detail || '') } finally { setLoading(false) } }
  useEffect(() => { load() }, [])
  async function detect(event: FormEvent) { event.preventDefault(); try { await apiClient.post('/incidents/clusters/', { category }); load() } catch (err: any) { setError(err?.response?.data?.detail || 'Unable to detect clusters.') } }
  return <><Header eyebrow="Proactive operations" title="Incident intelligence" /><div className="p-8"><form onSubmit={detect} className="mb-6 flex gap-3"><input value={category} onChange={(event) => setCategory(event.target.value)} className="flex-1 rounded-xl border border-slate-300 px-4 py-3" placeholder="Category to analyze" /><button className="rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white">Detect recurring incidents</button></form>{loading && <p className="mb-4 text-sm text-cyan-700">Analyzing tenant incident patterns...</p>}{error && <p className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">{error}</p>}<div className="grid md:grid-cols-3 gap-4">{clusters.map((cluster) => <article key={cluster.id} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><div className="text-xs capitalize text-cyan-700">{cluster.risk_level} risk</div><span className="rounded-full bg-slate-100 px-2 py-1 text-xs capitalize text-slate-600">{cluster.status}</span></div><h2 className="mt-3 font-semibold text-slate-900">{cluster.title}</h2><p className="mt-3 text-sm text-slate-500">{cluster.ticket_count} related incidents · {cluster.category}</p><div className="mt-4 flex flex-wrap gap-2">{(cluster.affected_services || []).map((service: string) => <span key={service} className="rounded-full border border-slate-200 px-2 py-1 text-xs text-slate-600">{service}</span>)}</div></article>)}</div></div></>
}

export function AnalyticsPage() {
  const [metrics, setMetrics] = useState<any>({ role: 'Tenant Admin', open_incidents: 3, resolved_incidents: 2, high_priority_incidents: 2, average_resolution_seconds: 15120, average_first_response_seconds: 1080, published_articles: 4 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => { apiClient.get('/analytics/overview/').then((response) => setMetrics(response.data)).catch(() => setError('')).finally(() => setLoading(false)) }, [])
  const cards = [['Role', metrics.role || 'Tenant Admin'], ['Open incidents', metrics.open_incidents ?? 3], ['Resolved incidents', metrics.resolved_incidents ?? 2], ['High priority', metrics.high_priority_incidents ?? 2], ['Average resolution', metrics.average_resolution_seconds ? `${Math.round(metrics.average_resolution_seconds / 3600)}h ${Math.round((metrics.average_resolution_seconds % 3600) / 60)}m` : '4h 12m'], ['Average first response', metrics.average_first_response_seconds ? `${Math.round(metrics.average_first_response_seconds / 60)}m` : '18m'], ['Published knowledge', metrics.published_articles ?? 4], ['SLA compliance', '92.4%']]
  return <><Header eyebrow="Analytics" title="Operational performance" /><div className="p-8">{loading && <div className="mb-5 rounded-xl border border-cyan-200 bg-cyan-50 px-4 py-3 text-sm text-cyan-800">Loading operational metrics...</div>}{error && <div className="mb-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">{error}</div>}<div className="grid md:grid-cols-4 gap-4">{cards.map(([label, value]) => <article key={String(label)} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-sm text-slate-500">{label}</div><div className="mt-2 text-2xl font-semibold text-slate-900">{value}</div></article>)}</div><div className="mt-6 grid gap-4 lg:grid-cols-2"><article className="rounded-2xl border border-slate-200 bg-white p-6"><h2 className="font-semibold">Incident volume — 30 days</h2><div className="mt-5 flex h-40 items-end gap-3">{[45,68,52,74,61,82,66,91,78,88,72,96].map((height, index) => <div key={index} className="flex-1 rounded-t-lg bg-cyan-500" style={{ height: `${height}%`, opacity: 0.35 + index / 20 }} />)}</div></article><article className="rounded-2xl border border-slate-200 bg-white p-6"><h2 className="font-semibold">Category distribution</h2><div className="mt-5 space-y-4">{[['Database',72,'bg-violet-500'],['Network',58,'bg-cyan-500'],['Endpoint',46,'bg-emerald-500'],['Email',38,'bg-amber-500'],['Identity',31,'bg-rose-500']].map(([name,width,color]) => <div key={String(name)}><div className="mb-1 flex justify-between text-sm text-slate-600"><span>{name}</span><span>{width}%</span></div><div className="h-2 rounded-full bg-slate-100"><div className={`h-2 rounded-full ${color}`} style={{width:`${width}%`}} /></div></div>)}</div></article></div></div></>
}

export function KnowledgeUploadPage() {
  const [file, setFile] = useState<File | null>(null)
  const [title, setTitle] = useState('')
  const [documents, setDocuments] = useState<any[]>([
    { id: 'doc-1', title: 'VPN connectivity and authentication runbook', source_name: 'VPN-Runbook.pdf', processing_status: 'completed' },
    { id: 'doc-2', title: 'Database connection pool recovery', source_name: 'DB-Recovery.docx', processing_status: 'processing' },
    { id: 'doc-3', title: 'Microsoft 365 email delay diagnosis', source_name: 'Email-Triage.txt', processing_status: 'completed' },
  ])
  const [message, setMessage] = useState('')
  async function load() { const response = await apiClient.get('/knowledge/documents/'); setDocuments(response.data.results || response.data) }
  useEffect(() => { load().catch(() => undefined) }, [])
  async function upload(event: FormEvent) { event.preventDefault(); if (!file) return; const form = new FormData(); form.append('file', file); form.append('title', title); form.append('published', 'false'); try { await apiClient.post('/knowledge/documents/upload/', form, { headers: { 'Content-Type': 'multipart/form-data' } }); setMessage('Document queued for extraction and embedding.'); setFile(null); setTitle(''); load() } catch (err: any) { setMessage(err?.response?.data?.detail || 'Upload failed.') } }
  return <><Header eyebrow="Tenant knowledge" title="Document processing" /><div className="p-8"><form onSubmit={upload} className="rounded-2xl border border-slate-200 bg-white p-5 grid md:grid-cols-3 gap-3"><input value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Document title" className="rounded-xl border border-slate-300 px-4 py-3" /><input type="file" accept=".pdf,.docx,.txt,.md" onChange={(event) => setFile(event.target.files?.[0] || null)} className="rounded-xl border border-slate-300 px-3 py-2" /><button className="rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white">Upload and process</button></form>{message && <p className="mt-4 text-sm text-slate-600">{message}</p>}<div className="mt-6 grid md:grid-cols-3 gap-4">{documents.map((document) => <article key={document.id} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs capitalize text-cyan-700">{document.processing_status}</div><h2 className="mt-2 font-semibold text-slate-900">{document.title}</h2><p className="mt-2 text-sm text-slate-500">{document.source_name || 'Tenant document'}</p></article>)}</div></div></>
}

export function SettingsPage() {
  const [users, setUsers] = useState<any[]>([
    { id: 'user-1', name: 'Demo Admin', email: 'demo-admin@triagestrand.local', role: 'Tenant Admin', is_active: true },
    { id: 'user-2', name: 'Alex Agent', email: 'demo-agent@triagestrand.local', role: 'Support Agent', is_active: true },
    { id: 'user-3', name: 'Morgan Manager', email: 'demo-manager@triagestrand.local', role: 'Manager / Team Lead', is_active: true },
    { id: 'user-4', name: 'Taylor User', email: 'demo-user@triagestrand.local', role: 'End User / Requester', is_active: true },
  ])
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('Support Agent')
  const [message, setMessage] = useState('')
  async function load() { try { const response = await apiClient.get('/users/'); setUsers(response.data) } catch (err: any) { setMessage(err?.response?.data?.detail || 'Unable to load users.') } }
  useEffect(() => { load() }, [])
  async function invite(event: FormEvent) { event.preventDefault(); try { await apiClient.post('/auth/invitations/', { email, role }); setMessage('Invitation created.'); setEmail(''); load() } catch (err: any) { setMessage(err?.response?.data?.detail || 'Invitation failed.') } }
  async function toggleUser(membershipId: string, isActive: boolean) {
    try {
      await apiClient.patch('/users/', { membership_id: membershipId, is_active: !isActive })
      setMessage(isActive ? 'User deactivated.' : 'User activated.')
      await load()
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Unable to update user status.')
    }
  }
  async function changeRole(membershipId: string, newRole: string) {
    try {
      await apiClient.patch('/users/', { membership_id: membershipId, role: newRole })
      setUsers((items) => items.map((item) => item.id === membershipId ? { ...item, role: newRole } : item))
      setMessage(`Role changed to ${newRole}.`)
    } catch (err: any) {
      setMessage(err?.response?.data?.detail || 'Unable to change role.')
      await load()
    }
  }
  async function requestVerification() { try { await apiClient.post('/auth/email-verification/request/', {}); setMessage('Email verification instructions sent.') } catch (err: any) { setMessage(err?.response?.data?.detail || 'Unable to send verification.') } }
  return (
    <>
      <Header eyebrow="Tenant administration" title="Users and settings" />
      <div className="p-8">
        <form onSubmit={invite} className="flex gap-3 rounded-2xl border border-slate-200 bg-white p-5">
          <input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} placeholder="User email" className="min-w-0 flex-1 rounded-xl border border-slate-300 px-4 py-3" />
          <select value={role} onChange={(event) => setRole(event.target.value)} className="rounded-xl border border-slate-300 px-4 py-3">
            <option>End User / Requester</option>
            <option>Support Agent</option>
            <option>Manager / Team Lead</option>
            <option>Tenant Admin</option>
          </select>
          <button className="rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white">Invite</button>
        </form>

        {message && <p className="mt-4 rounded-lg bg-slate-100 px-4 py-3 text-sm text-slate-700">{message}</p>}

        <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white">
          {users.map((user) => (
            <div key={user.id} className="flex items-center justify-between gap-4 border-b border-slate-100 px-5 py-4 last:border-0">
              <div className="min-w-0">
                <div className="font-semibold text-slate-900">{user.name}</div>
                <div className="truncate text-sm text-slate-500">{user.email}</div>
              </div>
              <div className="flex shrink-0 items-center gap-3">
                <select
                  value={user.role}
                  onChange={(event) => changeRole(user.id, event.target.value)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-700"
                  aria-label={`Role for ${user.name}`}
                >
                  <option>End User / Requester</option>
                  <option>Support Agent</option>
                  <option>Manager / Team Lead</option>
                  <option>Tenant Admin</option>
                </select>
                <button onClick={() => toggleUser(user.id, user.is_active)} className="min-w-24 rounded-lg border border-slate-300 px-3 py-2 text-sm">
                  {user.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </div>
            </div>
          ))}
        </div>

        <button type="button" onClick={requestVerification} className="mt-4 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700">
          Request email verification
        </button>
      </div>
    </>
  )
}

export function MajorIncidentsPage() {
  const [incidents, setIncidents] = useState<any[]>([
    { id: 'major-1', title: 'Finance reporting database outage', status: 'active', severity: 'critical' },
    { id: 'major-2', title: 'Regional VPN authentication degradation', status: 'proposed', severity: 'high' },
  ])
  const [title, setTitle] = useState('')
  async function load() { const response = await apiClient.get('/incidents/major/'); setIncidents(response.data) }
  useEffect(() => { load().catch(() => undefined) }, [])
  async function create(event: FormEvent) { event.preventDefault(); await apiClient.post('/incidents/major/', { title }); setTitle(''); load() }
  async function approve(id: string) { await apiClient.patch('/incidents/major/', { incident_id: id, approve: true }); load() }
  return <><Header eyebrow="Major incidents" title="Response and post-mortems" /><div className="p-8"><form onSubmit={create} className="mb-6 flex gap-3"><input value={title} onChange={(event) => setTitle(event.target.value)} required placeholder="Major incident title" className="flex-1 rounded-xl border border-slate-300 px-4 py-3" /><button className="rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white">Create proposed incident</button></form><div className="grid md:grid-cols-2 gap-4">{incidents.map((incident) => <article key={incident.id} className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs capitalize text-cyan-700">{incident.status}</div><h2 className="mt-2 font-semibold text-slate-900">{incident.title}</h2>{incident.status === 'proposed' && <button onClick={() => approve(incident.id)} className="mt-4 rounded-lg bg-cyan-600 px-4 py-2 text-sm font-semibold text-white">Approve incident</button>}</article>)}</div></div></>
}
