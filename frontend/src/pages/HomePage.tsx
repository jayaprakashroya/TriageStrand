import { Link } from 'react-router-dom'

const features = [
	{
		number: '01',
		title: 'Understand every incident',
		text: 'Gemini analyzes incident descriptions, extracts category, priority, severity, components and urgency, and returns structured evidence-ready recommendations.',
	},
	{
		number: '02',
		title: 'Retrieve private organizational knowledge',
		text: 'Documents are extracted, chunked and embedded with MiniLM, then retrieved through tenant-filtered pgvector and pgvector. Every result stays inside the correct organization.',
	},
	{
		number: '03',
		title: 'Detect patterns and operational risk',
		text: 'Recurring incidents, unusual volume, SLA deadlines and high-risk tickets are grouped and surfaced before they become major operational problems.',
	},
	{
		number: '04',
		title: 'Assist agents through resolution',
		text: 'Agents receive RCA, similar resolved incidents, routing suggestions, reply drafts, resolution confidence and post-mortem support inside the incident workflow.',
	},
]

const workflow = [
	['1', 'Create or describe', 'A requester submits a ticket or describes an issue through the conversational or voice interface.'],
	['2', 'Analyze intelligently', 'The platform validates, embeds and retrieves tenant-specific evidence using MiniLM, pgvector and Gemini.'],
	['3', 'Recommend responsibly', 'Classification, RCA and routing remain advisory until a qualified user approves or edits the result.'],
	['4', 'Resolve and learn', 'Verified resolutions update history, knowledge drafts and future recommendation quality without trusting unverified AI output.'],
]

export function HomePage() {
	return (
		<main className="min-h-screen overflow-hidden bg-[#F8FAFC] text-slate-950">
			<header className="border-b border-slate-200 bg-white">
				<div className="mx-auto flex h-16 max-w-[1180px] items-center justify-between px-5 lg:px-8">
					<Link to="/" className="flex items-center gap-2.5 text-[15px] font-bold">
						<span className="grid size-9 place-items-center rounded-lg bg-[#4F46E5] text-sm text-white">T</span>TriageStrand
					</Link>
					<nav className="hidden items-center gap-7 text-sm text-slate-600 md:flex">
						<a href="#platform" className="hover:text-slate-950">Platform</a>
						<a href="#workflow" className="hover:text-slate-950">How it works</a>
						<a href="#security" className="hover:text-slate-950">Security</a>
					</nav>
					<div className="flex items-center gap-2"><Link to="/login" className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-700">Sign in</Link><Link to="/login" className="rounded-lg bg-[#4F46E5] px-4 py-2.5 text-sm font-semibold text-white">Explore demo</Link></div>
				</div>
			</header>

			<section className="relative border-b border-slate-200 bg-white">
				<div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_30%,rgba(79,70,229,.09),transparent_28%),linear-gradient(to_right,#eef2ff_1px,transparent_1px)] bg-[size:auto,72px_72px]" />
				<div className="relative mx-auto grid max-w-[1180px] items-center gap-12 px-5 py-16 lg:grid-cols-[.82fr_1.18fr] lg:px-8 lg:py-24">
					<div>
						<div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.12em] text-indigo-700"><span className="size-1.5 rounded-full bg-indigo-500"/>AI-native operations platform</div>
						<h1 className="mt-6 max-w-xl text-5xl font-semibold leading-[1.05] tracking-[-0.04em] lg:text-6xl">Resolve incidents before they become outages.</h1>
						<p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">Turn every service request into a structured, evidence-backed resolution workflow with AI classification, knowledge retrieval, incident correlation and human approval.</p>
						<div className="mt-8 flex flex-wrap gap-3"><Link to="/login" className="rounded-lg bg-slate-950 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-slate-300">Open the live demo</Link><a href="#platform" className="rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700">See platform capabilities</a></div>
						<div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-500"><span>✓ Multi-tenant isolation</span><span>✓ Human-approved AI</span><span>✓ Real-time updates</span></div>
					</div>
					<div className="relative">
						<div className="absolute -inset-5 rounded-[28px] bg-indigo-500/10 blur-2xl" />
						<div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_24px_70px_rgba(15,23,42,.16)]">
							<div className="flex h-12 items-center justify-between border-b border-slate-200 px-4"><div className="flex items-center gap-2"><span className="grid size-7 place-items-center rounded-md bg-indigo-600 text-[10px] font-bold text-white">T</span><span className="text-xs font-bold">TriageStrand</span></div><div className="grid size-7 place-items-center rounded-full bg-slate-900 text-[9px] font-bold text-white">AM</div></div>
							<div className="grid grid-cols-[130px_1fr] min-h-[390px]"><aside className="border-r border-slate-200 bg-slate-50 p-3 text-[9px]"><div className="mb-3 font-bold uppercase tracking-wider text-slate-400">Main</div><div className="space-y-1"><div className="rounded-md bg-indigo-100 px-2 py-2 font-semibold text-indigo-700">▦ Overview</div><div className="rounded-md px-2 py-2 text-slate-500">▤ Incidents</div><div className="rounded-md px-2 py-2 text-slate-500">✦ AI Assistant</div><div className="rounded-md px-2 py-2 text-slate-500">▱ Knowledge</div><div className="rounded-md px-2 py-2 text-slate-500">⌁ Analytics</div></div></aside>
							<div className="p-4"><div className="flex items-end justify-between"><div><div className="text-[9px] font-bold uppercase tracking-wider text-indigo-600">Operations</div><h3 className="mt-1 text-lg font-semibold">Good morning, Alex</h3></div><button className="rounded-md bg-indigo-600 px-2.5 py-1.5 text-[9px] font-semibold text-white">+ New incident</button></div>
							<div className="mt-4 grid grid-cols-4 gap-2">{[['Open','128'],['Reply','24'],['Resolved','342'],['At risk','2']].map(([label,value])=><div key={label} className="rounded-lg border border-slate-200 p-2"><div className="text-[8px] text-slate-400">{label}</div><div className="mt-1 text-sm font-bold">{value}</div></div>)}</div>
							<div className="mt-3 grid grid-cols-[1.45fr_.55fr] gap-2"><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">Incident volume</div><svg viewBox="0 0 300 100" className="mt-3 h-24 w-full"><polyline points="0,75 50,48 100,63 150,32 200,52 250,26 300,42" fill="none" stroke="#4F46E5" strokeWidth="3"/><polyline points="0,88 50,72 100,76 150,58 200,68 250,44 300,56" fill="none" stroke="#22C55E" strokeWidth="2"/></svg></div><div className="space-y-2"><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">AI activity</div><div className="mt-2 rounded-md bg-indigo-50 p-2 text-[8px] leading-4 text-indigo-700">Cluster detected in database incidents.</div></div><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">Satisfaction</div><div className="mt-2 text-lg font-bold">94%</div></div></div></div></div></div>
						</div>
					</div>
				</div>
			</section>

			<section id="platform" className="border-b border-slate-200 bg-white py-20"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><p className="text-xs font-bold uppercase tracking-[0.16em] text-indigo-600">Built for IT operations</p><h2 className="mt-3 max-w-2xl text-4xl font-semibold tracking-tight">One intelligent workspace for the complete incident lifecycle.</h2><div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">{features.map((feature)=><article key={feature.number} className="rounded-xl border border-slate-200 p-6 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-lg"><div className="grid size-9 place-items-center rounded-lg bg-indigo-50 text-xs font-bold text-indigo-700">{feature.number}</div><h3 className="mt-5 font-semibold">{feature.title}</h3><p className="mt-3 text-sm leading-6 text-slate-500">{feature.text}</p></article>)}</div></div></section>

			<section id="workflow" className="py-20"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><div className="text-center"><p className="text-xs font-bold uppercase tracking-[0.16em] text-indigo-600">How it works</p><h2 className="mt-3 text-4xl font-semibold tracking-tight">From symptom to verified resolution</h2></div><div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">{workflow.map(([number,title,text])=><article key={number} className="rounded-xl border border-slate-200 bg-white p-6"><span className="grid size-8 place-items-center rounded-full bg-slate-950 text-xs font-bold text-white">{number}</span><h3 className="mt-5 font-semibold">{title}</h3><p className="mt-3 text-sm leading-6 text-slate-500">{text}</p></article>)}</div></div></section>

			<section id="security" className="border-t border-slate-200 bg-white py-16"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><div className="relative overflow-hidden rounded-2xl border border-indigo-100 bg-[linear-gradient(135deg,#EEF2FF_0%,#FFFFFF_58%,#F5F3FF_100%)] px-7 py-9 md:px-10"><div className="absolute right-0 top-0 h-full w-1/3 bg-[radial-gradient(circle_at_center,rgba(79,70,229,.13),transparent_65%)]"/><div className="relative flex flex-col items-start justify-between gap-7 md:flex-row md:items-center"><div><p className="text-[11px] font-bold uppercase tracking-[0.16em] text-indigo-600">Start exploring</p><h2 className="mt-2 max-w-xl text-3xl font-semibold tracking-tight text-slate-950">Give every incident a faster, evidence-backed path to resolution.</h2><p className="mt-3 text-sm text-slate-600">Use the demo workspace to explore incidents, AI analysis and operational reporting.</p></div><div className="shrink-0 rounded-xl border border-slate-200 bg-white p-3 shadow-sm"><p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Demo administrator</p><p className="mt-1 text-xs font-semibold text-slate-800">demo-admin@triagestrand.local</p><p className="mt-1 text-xs text-slate-500">Password: StrongPass123!</p><Link to="/login" className="mt-3 block rounded-lg bg-slate-950 px-5 py-2.5 text-center text-xs font-bold text-white">Open application</Link></div></div></div></div></section>
			<footer className="border-t border-slate-100 bg-white"><div className="mx-auto flex max-w-[1180px] flex-col gap-3 px-5 py-7 text-xs text-slate-400 sm:flex-row sm:items-center sm:justify-between lg:px-8"><span>© 2026 TriageStrand. All rights reserved.</span><div className="flex gap-5"><a href="#platform" className="hover:text-slate-700">Platform</a><a href="#security" className="hover:text-slate-700">Security</a><a href="mailto:support@triagestrand.local" className="hover:text-slate-700">Support</a></div></div></footer>
		</main>
	)
}

export function LegacyHomePage() {
	return (
		<main className="min-h-screen overflow-hidden bg-[#F8FAFC] text-slate-950">
			<header className="border-b border-slate-200 bg-white">
				<div className="mx-auto flex h-16 max-w-[1180px] items-center justify-between px-5 lg:px-8">
					<Link to="/" className="flex items-center gap-2.5 text-[15px] font-bold">
						<span className="grid size-9 place-items-center rounded-lg bg-[#4F46E5] text-sm text-white">T</span>TriageStrand
					</Link>
					<nav className="hidden items-center gap-7 text-sm text-slate-600 md:flex">
						<a href="#platform" className="hover:text-slate-950">Platform</a>
						<a href="#workflow" className="hover:text-slate-950">How it works</a>
						<a href="#security" className="hover:text-slate-950">Security</a>
					</nav>
					<div className="flex items-center gap-2"><Link to="/login" className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-700">Sign in</Link><Link to="/login" className="rounded-lg bg-[#4F46E5] px-4 py-2.5 text-sm font-semibold text-white">Explore demo</Link></div>
				</div>
			</header>

			<section className="relative border-b border-slate-200 bg-white">
				<div className="absolute inset-0 bg-[radial-gradient(circle_at_75%_30%,rgba(79,70,229,.09),transparent_28%),linear-gradient(to_right,#eef2ff_1px,transparent_1px)] bg-[size:auto,72px_72px]" />
				<div className="relative mx-auto grid max-w-[1180px] items-center gap-12 px-5 py-16 lg:grid-cols-[.82fr_1.18fr] lg:px-8 lg:py-24">
					<div>
						<div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.12em] text-indigo-700"><span className="size-1.5 rounded-full bg-indigo-500"/>AI-native operations platform</div>
						<h1 className="mt-6 max-w-xl text-5xl font-semibold leading-[1.05] tracking-[-0.04em] lg:text-6xl">Resolve incidents before they become outages.</h1>
						<p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">Turn every service request into a structured, evidence-backed resolution workflow with AI classification, knowledge retrieval, incident correlation and human approval.</p>
						<div className="mt-8 flex flex-wrap gap-3"><Link to="/login" className="rounded-lg bg-slate-950 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-slate-300">Open the live demo</Link><a href="#platform" className="rounded-lg border border-slate-200 bg-white px-5 py-3 text-sm font-semibold text-slate-700">See platform capabilities</a></div>
						<div className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-500"><span>✓ Multi-tenant isolation</span><span>✓ Human-approved AI</span><span>✓ Real-time updates</span></div>
					</div>
					<div className="relative">
						<div className="absolute -inset-5 rounded-[28px] bg-indigo-500/10 blur-2xl" />
						<div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_24px_70px_rgba(15,23,42,.16)]">
							<div className="flex h-12 items-center justify-between border-b border-slate-200 px-4"><div className="flex items-center gap-2"><span className="grid size-7 place-items-center rounded-md bg-indigo-600 text-[10px] font-bold text-white">T</span><span className="text-xs font-bold">TriageStrand</span></div><div className="grid size-7 place-items-center rounded-full bg-slate-900 text-[9px] font-bold text-white">AM</div></div>
							<div className="grid grid-cols-[130px_1fr] min-h-[390px]"><aside className="border-r border-slate-200 bg-slate-50 p-3 text-[9px]"><div className="mb-3 font-bold uppercase tracking-wider text-slate-400">Main</div><div className="space-y-1"><div className="rounded-md bg-indigo-100 px-2 py-2 font-semibold text-indigo-700">▦ Overview</div><div className="rounded-md px-2 py-2 text-slate-500">▤ Incidents</div><div className="rounded-md px-2 py-2 text-slate-500">✦ AI Assistant</div><div className="rounded-md px-2 py-2 text-slate-500">▱ Knowledge</div><div className="rounded-md px-2 py-2 text-slate-500">⌁ Analytics</div></div></aside>
							<div className="p-4"><div className="flex items-end justify-between"><div><div className="text-[9px] font-bold uppercase tracking-wider text-indigo-600">Operations</div><h3 className="mt-1 text-lg font-semibold">Good morning, Alex</h3></div><button className="rounded-md bg-indigo-600 px-2.5 py-1.5 text-[9px] font-semibold text-white">+ New incident</button></div>
							<div className="mt-4 grid grid-cols-4 gap-2">{[['Open','128'],['Reply','24'],['Resolved','342'],['At risk','2']].map(([label,value])=><div key={label} className="rounded-lg border border-slate-200 p-2"><div className="text-[8px] text-slate-400">{label}</div><div className="mt-1 text-sm font-bold">{value}</div></div>)}</div>
							<div className="mt-3 grid grid-cols-[1.45fr_.55fr] gap-2"><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">Incident volume</div><svg viewBox="0 0 300 100" className="mt-3 h-24 w-full"><polyline points="0,75 50,48 100,63 150,32 200,52 250,26 300,42" fill="none" stroke="#4F46E5" strokeWidth="3"/><polyline points="0,88 50,72 100,76 150,58 200,68 250,44 300,56" fill="none" stroke="#22C55E" strokeWidth="2"/></svg></div><div className="space-y-2"><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">AI activity</div><div className="mt-2 rounded-md bg-indigo-50 p-2 text-[8px] leading-4 text-indigo-700">Cluster detected in database incidents.</div></div><div className="rounded-lg border border-slate-200 p-3"><div className="text-[9px] font-semibold">Satisfaction</div><div className="mt-2 text-lg font-bold">94%</div></div></div></div></div></div>
						</div>
					</div>
				</div>
			</section>

			<section id="platform" className="border-b border-slate-200 bg-white py-20"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><p className="text-xs font-bold uppercase tracking-[0.16em] text-indigo-600">Built for IT operations</p><h2 className="mt-3 max-w-2xl text-4xl font-semibold tracking-tight">One intelligent workspace for the complete incident lifecycle.</h2><div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">{features.map((feature)=><article key={feature.number} className="rounded-xl border border-slate-200 p-6 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-lg"><div className="grid size-9 place-items-center rounded-lg bg-indigo-50 text-xs font-bold text-indigo-700">{feature.number}</div><h3 className="mt-5 font-semibold">{feature.title}</h3><p className="mt-3 text-sm leading-6 text-slate-500">{feature.text}</p></article>)}</div></div></section>

			<section id="workflow" className="py-20"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><div className="text-center"><p className="text-xs font-bold uppercase tracking-[0.16em] text-indigo-600">How it works</p><h2 className="mt-3 text-4xl font-semibold tracking-tight">From symptom to verified resolution</h2></div><div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-4">{workflow.map(([number,title,text])=><article key={number} className="rounded-xl border border-slate-200 bg-white p-6"><span className="grid size-8 place-items-center rounded-full bg-slate-950 text-xs font-bold text-white">{number}</span><h3 className="mt-5 font-semibold">{title}</h3><p className="mt-3 text-sm leading-6 text-slate-500">{text}</p></article>)}</div></div></section>

			<section id="security" className="border-t border-slate-200 bg-white py-16"><div className="mx-auto max-w-[1180px] px-5 lg:px-8"><div className="relative overflow-hidden rounded-2xl border border-indigo-100 bg-[linear-gradient(135deg,#EEF2FF_0%,#FFFFFF_58%,#F5F3FF_100%)] px-7 py-9 md:px-10"><div className="absolute right-0 top-0 h-full w-1/3 bg-[radial-gradient(circle_at_center,rgba(79,70,229,.13),transparent_65%)]"/><div className="relative flex flex-col items-start justify-between gap-7 md:flex-row md:items-center"><div><p className="text-[11px] font-bold uppercase tracking-[0.16em] text-indigo-600">Start exploring</p><h2 className="mt-2 max-w-xl text-3xl font-semibold tracking-tight text-slate-950">Give every incident a faster, evidence-backed path to resolution.</h2><p className="mt-3 text-sm text-slate-600">Use the demo workspace to explore incidents, AI analysis and operational reporting.</p></div><div className="shrink-0 rounded-xl border border-slate-200 bg-white p-3 shadow-sm"><p className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Demo administrator</p><p className="mt-1 text-xs font-semibold text-slate-800">demo-admin@triagestrand.local</p><p className="mt-1 text-xs text-slate-500">Password: StrongPass123!</p><Link to="/login" className="mt-3 block rounded-lg bg-slate-950 px-5 py-2.5 text-center text-xs font-bold text-white">Open application</Link></div></div></div></div></section>
			<footer className="border-t border-slate-100 bg-white"><div className="mx-auto flex max-w-[1180px] flex-col gap-3 px-5 py-7 text-xs text-slate-400 sm:flex-row sm:items-center sm:justify-between lg:px-8"><span>© 2026 TriageStrand. All rights reserved.</span><div className="flex gap-5"><a href="#platform" className="hover:text-slate-700">Platform</a><a href="#security" className="hover:text-slate-700">Security</a><a href="mailto:support@triagestrand.local" className="hover:text-slate-700">Support</a></div></div></footer>
		</main>
	)
}
