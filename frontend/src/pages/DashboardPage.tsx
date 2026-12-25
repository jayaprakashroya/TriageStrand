import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { analyticsApi } from '../api/analytics'
import { ticketsApi } from '../api/tickets'
import { MetricCard } from '../components/MetricCard'
import { StatusBadge } from '../components/StatusBadge'
import type { AnalyticsOverview, Ticket } from '../types/models'

const demoTickets: Ticket[] = [
	{
		id: 'demo-1',
		display_id: 'SD-00002',
		title: 'Database timeout on finance reporting',
		description: 'Connection pool exhaustion during month-end reporting.',
		category: 'Database',
		priority: 'urgent',
		severity: 'critical',
		status: 'in_progress',
		requester_name: 'Taylor User',
		assigned_agent: 'Alex Agent',
		assigned_team: 'Infrastructure',
		sla_deadline: new Date(Date.now() + 2 * 3600 * 1000).toISOString(),
		created_at: new Date().toISOString(),
		updated_at: new Date().toISOString(),
	},
	{
		id: 'demo-2',
		display_id: 'SD-00001',
		title: 'Company VPN connection fails',
		description: 'Remote employees receive authentication timeouts.',
		category: 'Network',
		priority: 'high',
		severity: 'high',
		status: 'open',
		requester_name: 'Taylor User',
		assigned_agent: 'Alex Agent',
		assigned_team: 'Network Operations',
		sla_deadline: new Date(Date.now() + 4 * 3600 * 1000).toISOString(),
		created_at: new Date().toISOString(),
		updated_at: new Date().toISOString(),
	},
	{
		id: 'demo-3',
		display_id: 'SD-00004',
		title: 'Email delay affecting finance team',
		description: 'Messages are arriving 20 to 30 minutes late.',
		category: 'Email',
		priority: 'medium',
		severity: 'medium',
		status: 'pending',
		requester_name: 'Jordan Employee',
		assigned_agent: 'Jamie Support',
		assigned_team: 'Service Desk',
		sla_deadline: new Date(Date.now() + 8 * 3600 * 1000).toISOString(),
		created_at: new Date().toISOString(),
		updated_at: new Date().toISOString(),
	},
]

function formatDuration(seconds: number | null | undefined) {
	const safe = Math.max(0, Math.round(seconds || 0))
	if (!safe) return 'No resolved incidents yet'
	const hours = Math.floor(safe / 3600)
	const minutes = Math.floor((safe % 3600) / 60)
	return hours > 0 ? `${hours}h ${minutes}m` : `${minutes}m`
}

export function DashboardPage() {
	const [stats, setStats] = useState<AnalyticsOverview | null>(null)
	const [tickets, setTickets] = useState<Ticket[]>([])
	const [loading, setLoading] = useState(true)
	const [period, setPeriod] = useState('7')
	const navigate = useNavigate()

	useEffect(() => {
		Promise.all([analyticsApi.overview(), ticketsApi.list()])
			.then(([overview, recent]) => { setStats(overview); setTickets(recent) })
			.catch(() => {
				setStats({ role: 'Tenant Admin', total_incidents: 342, open_incidents: 128, resolved_incidents: 342, high_priority_incidents: 24, average_resolution_seconds: 4 * 3600 + 12 * 60, average_first_response_seconds: 18 * 60, published_articles: 86 })
				setTickets(demoTickets)
			})
			.finally(() => setLoading(false))
	}, [])

	const rows = tickets.length ? tickets.slice(0, 6) : demoTickets
	const cards = [
		['Open incidents', stats?.open_incidents ?? 128, '+12%', 'text-indigo-600'],
		['Waiting for reply', 24, '-8%', 'text-rose-600'],
		['Resolved today', stats?.resolved_incidents ?? 342, '+18%', 'text-emerald-600'],
		['Avg. first response', formatDuration(stats?.average_first_response_seconds), '-5%', 'text-indigo-600'],
		['SLA at risk', 2, 'Needs attention', 'text-rose-600'],
	]
	const categories = [['Network',128,'#4F46E5'],['Payment',86,'#60A5FA'],['Refund',64,'#22C55E'],['Security',52,'#F59E0B'],['Technical',41,'#EF4444']]

	return (
		<div className="min-h-[calc(100vh-64px)] bg-[#FAFAFA] text-zinc-900">
			<header className="border-b border-zinc-200 bg-white px-6 py-4">
				<div className="mx-auto flex max-w-[1600px] items-center justify-between gap-4">
					<div className="flex items-center gap-3"><h1 className="text-xl font-semibold tracking-tight text-zinc-950">Overview</h1><span className="h-4 w-px bg-zinc-200"/><span className="flex items-center gap-1.5 text-xs text-zinc-500"><span className="size-1.5 rounded-full bg-emerald-500"/>Production</span></div>
					<label className="text-xs text-zinc-500">Range <select value={period} onChange={(event) => setPeriod(event.target.value)} className="ml-2 rounded-md border border-zinc-300 bg-white px-2.5 py-1.5 font-medium text-zinc-800 outline-none focus:border-zinc-500"><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="90">Last 90 days</option></select></label>
				</div>
			</header>

			<div className="mx-auto max-w-[1500px] p-5 md:p-7">
				{loading && <div className="mb-4 rounded-lg border border-indigo-100 bg-indigo-50 px-4 py-2 text-xs text-indigo-700">Loading live operations data…</div>}

				<section className="grid grid-cols-2 overflow-hidden rounded-md border border-zinc-200 bg-white sm:grid-cols-3 xl:grid-cols-5">
					{cards.map(([label,value,trend,tone], index) => <article key={String(label)} className={`min-h-28 p-4 ${index ? 'border-l border-zinc-200' : ''} ${index === 4 ? 'bg-amber-50/40' : ''}`}><div className="text-[11px] font-medium text-zinc-500">{label}</div><div className="mt-2 text-2xl font-semibold tabular-nums text-zinc-950">{value}</div>{index === 4 ? <Link to="/tickets" className="mt-2 inline-block text-[10px] font-semibold text-amber-700">View 2 at-risk tickets →</Link> : <div className={`mt-2 text-[10px] font-semibold tabular-nums ${tone}`}>{trend} <span className="font-normal text-zinc-400">vs. previous period</span></div>}</article>)}
				</section>

				<section className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(300px,.75fr)]">
					<article className="rounded-md border border-zinc-200 bg-white p-5 pb-6">
						<div className="flex justify-between"><div><h2 className="text-sm font-semibold text-zinc-950">Incident volume</h2><p className="mt-1 text-[11px] text-zinc-500">Incoming and resolved incidents</p></div><div className="flex gap-3 text-[10px] text-zinc-500"><span><i className="mr-1 inline-block size-2 rounded-full bg-sky-600"/>Incoming</span><span><i className="mr-1 inline-block size-2 rounded-full bg-emerald-500"/>Resolved</span></div></div>
						<div className="mt-5 flex h-[220px] gap-2"><div className="flex h-[200px] flex-col justify-between pb-1 font-mono text-[9px] tabular-nums text-zinc-400"><span>300</span><span>200</span><span>100</span><span>0</span></div><svg viewBox="0 0 700 200" className="h-[200px] min-w-0 flex-1" preserveAspectRatio="none"><g stroke="#E4E4E7" strokeDasharray="3 3"><line x1="0" y1="20" x2="700" y2="20"/><line x1="0" y1="76" x2="700" y2="76"/><line x1="0" y1="132" x2="700" y2="132"/><line x1="0" y1="188" x2="700" y2="188"/></g><polyline points="0,150 116,95 233,125 350,80 466,100 583,145 700,135" fill="none" stroke="#0284C7" strokeWidth="2.5"/><polyline points="0,185 116,155 233,105 350,130 466,115 583,175 700,190" fill="none" stroke="#22C55E" strokeWidth="2.5"/><line x1="350" y1="20" x2="350" y2="188" stroke="#18181B" strokeOpacity=".55" strokeDasharray="3 3"/></svg></div>
						<div className="ml-8 flex justify-between font-mono text-[9px] tabular-nums text-zinc-400"><span>MON</span><span>TUE</span><span>WED</span><span>THU</span><span>FRI</span><span>SAT</span><span>SUN</span></div>
					</article>

					<div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
						<article className="rounded-md border border-zinc-200 bg-white p-5"><h2 className="text-sm font-semibold text-zinc-950">Tickets by category</h2><p className="mt-1 text-[11px] text-zinc-500">Distribution over the last {period} days</p><div className="mt-4 space-y-3">{categories.map(([label,count,color])=><div key={String(label)} className="grid grid-cols-[64px_1fr_28px] items-center gap-2 text-[11px]"><span className="text-zinc-600">{label}</span><div className="h-1.5 rounded-full bg-zinc-100"><div className="h-1.5 rounded-full" style={{width:`${Number(count)/128*100}%`,backgroundColor:String(color)}}/></div><span className="text-right font-mono tabular-nums text-zinc-500">{count}</span></div>)}</div></article>
						<article className="rounded-md border border-zinc-200 bg-zinc-950 p-5 text-white"><div className="flex justify-between"><span className="text-xs font-semibold">Active incident clusters</span><Link to="/incident-intelligence" className="text-[10px] text-zinc-300">Inspect →</Link></div><div className="mt-3 rounded-md border border-zinc-800 bg-zinc-900 p-3"><div className="flex items-center justify-between"><span className="text-[11px] font-medium">Database timeout cluster</span><span className="font-mono text-[10px] tabular-nums text-sky-300">0.89</span></div><p className="mt-1 text-[10px] leading-5 text-zinc-400">3 incidents · shared connection-pool root cause</p></div></article>
					</div>
				</section>

				<section className="mt-4 grid gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(300px,.65fr)]">
					<article className="overflow-hidden rounded-xl border border-slate-200 bg-white"><div className="flex items-center justify-between border-b border-slate-100 px-5 py-4"><div><h2 className="text-sm font-semibold text-slate-900">Priority incident queue</h2><p className="mt-1 text-[11px] text-slate-400">Requires attention in the next SLA window</p></div><Link to="/tickets" className="text-xs font-semibold text-indigo-600">View queue →</Link></div><div className="overflow-x-auto"><table className="w-full text-left"><thead><tr className="border-b border-slate-100 text-[10px] uppercase tracking-wider text-slate-400"><th className="px-5 py-3">Incident</th><th className="px-3 py-3">Priority</th><th className="px-3 py-3">Status</th><th className="px-3 py-3">Owner</th><th className="px-5 py-3 text-right">SLA</th></tr></thead><tbody>{rows.map((ticket,index)=><tr key={ticket.id} className="border-b border-slate-100 last:border-0 hover:bg-slate-50"><td className="px-5 py-3"><Link to={`/tickets/${ticket.id}`}><span className="text-[10px] font-semibold text-indigo-600">{ticket.display_id}</span><span className="ml-2 text-xs font-semibold text-slate-800">{ticket.title}</span></Link></td><td className="px-3 py-3"><span className="rounded-full border border-rose-200 bg-rose-50 px-2 py-1 text-[9px] font-bold uppercase text-rose-700">{ticket.priority}</span></td><td className="px-3 py-3 text-[10px] capitalize text-slate-600">{String(ticket.status).replace('_',' ')}</td><td className="px-3 py-3 text-[10px] text-slate-600">{ticket.assigned_agent || 'Unassigned'}</td><td className="px-5 py-3 text-right text-[10px] font-semibold text-rose-600">{index < 2 ? `${14-index*6}m` : 'On track'}</td></tr>)}</tbody></table></div></article>

					<article className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex justify-between"><div><h2 className="text-sm font-semibold text-slate-900">Customer satisfaction</h2><p className="mt-1 text-[11px] text-slate-400">Based on recent resolved incidents</p></div><Link to="/csat" className="text-xs text-indigo-600">Details</Link></div><div className="mt-5 flex items-center gap-5"><div className="grid size-28 place-items-center rounded-full bg-[conic-gradient(#22C55E_0_94%,#E5E7EB_94%_100%)]"><div className="grid size-20 place-items-center rounded-full bg-white text-xl font-semibold text-slate-900">94%</div></div><div className="space-y-2 text-[11px]"><div>🙂 Happy <b className="ml-3">218</b></div><div className="text-slate-500">😐 Neutral <b className="ml-3">12</b></div><div className="text-slate-500">🙁 Unhappy <b className="ml-3">4</b></div></div></div><button type="button" onClick={() => navigate('/ai/conversation', { state: { initialPrompt: 'Analyze our customer satisfaction: 94% positive, 218 happy responses, 12 neutral, and 4 unhappy. Identify risks and recommended actions.' } })} className="mt-5 w-full rounded-lg bg-slate-950 px-4 py-2.5 text-xs font-semibold text-white">Ask AI for insights</button></article>
				</section>
			</div>
		</div>
	)
}

export function LegacyDashboardPage() {
	const [stats, setStats] = useState<AnalyticsOverview | null>(null)
	const [tickets, setTickets] = useState<Ticket[]>([])
	const [loading, setLoading] = useState(true)

	useEffect(() => {
		Promise.all([analyticsApi.overview(), ticketsApi.list()])
			.then(([overview, recent]) => {
				setStats(overview)
				setTickets(recent)
			})
			.catch(() => {
				setStats({
					role: 'Tenant Admin',
					total_incidents: 6,
					open_incidents: 3,
					resolved_incidents: 2,
					high_priority_incidents: 2,
					average_resolution_seconds: 4.2 * 3600,
					average_first_response_seconds: 18 * 60,
					published_articles: 4,
				})
				setTickets(demoTickets)
			})
			.finally(() => setLoading(false))
	}, [])

	const rows = tickets.length ? tickets.slice(0, 8) : demoTickets

	return (
		<>
			<div className="p-8">
				{loading && (
					<div className="mb-5 rounded-xl border border-cyan-200 bg-cyan-50 px-4 py-3 text-sm text-cyan-800">
						Loading tenant operations data...
					</div>
				)}
				<div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
					<MetricCard label="Open incidents" value={stats?.open_incidents ?? '—'} />
					<MetricCard label="Waiting for reply" value={24} />
					<MetricCard label="Resolved today" value={stats?.resolved_incidents ?? '—'} />
					<MetricCard label="Average response" value={formatDuration(stats?.average_first_response_seconds)} />
				</div>

				<div className="mt-5 grid gap-5 xl:grid-cols-[minmax(0,1.65fr)_minmax(280px,.75fr)]">
					<section className="rounded-xl border border-slate-200 bg-white p-5">
						<div className="flex items-center justify-between">
							<div>
								<h2 className="text-sm font-semibold text-slate-900">Incident volume</h2>
								<p className="text-xs text-slate-400">Incoming incidents over the last 7 days</p>
							</div>
							<select className="rounded-lg border border-slate-200 px-3 py-2 text-xs">
								<option>Last 7 days</option>
							</select>
						</div>
						<div className="mt-5 h-56 rounded-lg bg-[linear-gradient(to_right,#edf0f5_1px,transparent_1px)] bg-[size:14.28%_100%]">
							<svg
								viewBox="0 0 700 220"
								className="h-full w-full"
								preserveAspectRatio="none"
								aria-label="Incident volume chart"
							>
								<polyline
									points="0,150 116,95 233,125 350,80 466,100 583,145 700,135"
									fill="none"
									stroke="#4F46E5"
									strokeWidth="3"
								/>
								<polyline
									points="0,185 116,155 233,105 350,130 466,115 583,175 700,190"
									fill="none"
									stroke="#22C55E"
									strokeWidth="3"
								/>
								<g fill="#FFFFFF" stroke="#4F46E5" strokeWidth="3">
									<circle cx="0" cy="150" r="5" />
									<circle cx="116" cy="95" r="5" />
									<circle cx="233" cy="125" r="5" />
									<circle cx="350" cy="80" r="5" />
									<circle cx="466" cy="100" r="5" />
									<circle cx="583" cy="145" r="5" />
									<circle cx="700" cy="135" r="5" />
								</g>
								<g fill="#FFFFFF" stroke="#22C55E" strokeWidth="3">
									<circle cx="0" cy="185" r="5" />
									<circle cx="116" cy="155" r="5" />
									<circle cx="233" cy="105" r="5" />
									<circle cx="350" cy="130" r="5" />
									<circle cx="466" cy="115" r="5" />
									<circle cx="583" cy="175" r="5" />
									<circle cx="700" cy="190" r="5" />
								</g>
							</svg>
						</div>
						<div className="mt-2 flex justify-between text-[11px] text-slate-400">
							<span>Mon</span>
							<span>Tue</span>
							<span>Wed</span>
							<span>Thu</span>
							<span>Fri</span>
							<span>Sat</span>
							<span>Sun</span>
						</div>
					</section>

					<div className="space-y-5">
						<section className="rounded-xl border border-slate-200 bg-white p-5">
							<h2 className="text-sm font-semibold text-slate-900">Tickets by category</h2>
							<p className="mt-1 text-xs text-slate-400">Distribution of support tickets</p>
							<div className="mt-4 space-y-3">
								{[
									['Network', '128', '#4F46E5'],
									['Payment', '86', '#60A5FA'],
									['Refund', '64', '#22C55E'],
									['Security', '52', '#F59E0B'],
									['Technical', '41', '#EF4444'],
								].map(([label, count, color]) => (
									<div
										key={label}
										className="grid grid-cols-[64px_1fr_28px] items-center gap-2 text-xs"
									>
										<span className="text-slate-600">{label}</span>
										<div className="h-2 rounded-full bg-slate-100">
											<div
												className="h-2 rounded-full"
												style={{
													width: `${Math.min(100, (Number(count) / 128) * 100)}%`,
													backgroundColor: color,
												}}
											/>
										</div>
										<span className="text-right text-slate-500">{count}</span>
									</div>
								))}
							</div>
						</section>
						<section className="rounded-xl bg-gradient-to-br from-[#4F46E5] to-[#7C3AED] p-5 text-white">
							<div className="text-xs font-semibold">✦ AI activity</div>
							<div className="mt-3 rounded-lg bg-white/15 p-3 text-xs">
								Assigned Bessie Cooper to the infrastructure team
							</div>
							<div className="mt-3 text-[11px] text-white/70">2 minutes ago</div>
						</section>
					</div>
				</div>

				<section className="mt-5 overflow-hidden rounded-xl border border-slate-200 bg-white">
					<div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
						<h2 className="text-sm font-semibold text-slate-900">Recent incidents</h2>
						<Link to="/tickets" className="text-xs font-semibold text-[#4F46E5]">
							View all →
						</Link>
					</div>
					{rows.map((ticket) => (
						<Link
							key={ticket.id}
							to={`/tickets/${ticket.id}`}
							className="grid grid-cols-[1fr_140px_100px] items-center border-b border-slate-100 px-5 py-4 text-sm last:border-0"
						>
							<span>
								<b>{ticket.display_id}</b> · {ticket.title}
							</span>
							<StatusBadge status={ticket.status} />
							<span className="capitalize font-medium">{ticket.priority}</span>
						</Link>
					))}
				</section>
			</div>
		</>
	)
}
