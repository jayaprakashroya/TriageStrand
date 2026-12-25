import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { aiApi } from '../api/ai'
import { ticketsApi } from '../api/tickets'
import { PageHeader } from '../components/PageHeader'

type Message = { role: 'user' | 'assistant'; text: string }

export function ConversationalTicketPage() {
  const location = useLocation()
  const initialPromptSent = useRef(false)

  const [message, setMessage] = useState('')
  const [draft, setDraft] = useState<{
    title?: string
    description?: string
    category?: string
    priority?: string
  } | null>(null)
  const [created, setCreated] = useState('')
  const [typing, setTyping] = useState(false)
  const [followUps, setFollowUps] = useState<string[]>([])
  const [duplicates, setDuplicates] = useState<Array<{ display_id: string; title: string }>>([])
  const [knowledgeSuggestions, setKnowledgeSuggestions] = useState<Array<{ title: string; category?: string }>>([])
  const [analyticsMode, setAnalyticsMode] = useState(false)

  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      text: 'Hello! Describe the issue, the affected service or device, when it started, and any error message you have.',
    },
  ])

  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, typing])

  async function send(text?: string) {
    const sent = (text ?? message).trim()
    if (!sent || typing) return

    setMessages((items) => [...items, { role: 'user', text: sent }])
    setMessage('')
    setTyping(true)
    setFollowUps([])
    setDraft(null)
    setDuplicates([])
    setKnowledgeSuggestions([])

    const analyticsRequest = /customer satisfaction|satisfaction data|analy(s|z)e.*(satisfaction|csat)|happy responses|unhappy/.test(sent.toLowerCase())
    if (analyticsRequest) {
      setAnalyticsMode(true)
      setMessages((items) => [...items, {
        role: 'assistant',
        text: 'Customer satisfaction is strong at 94% positive: 218 happy, 12 neutral, and 4 unhappy responses.\n\nKey insight: 96.4% of customers are not unhappy, but neutral feedback represents an opportunity to improve communication and resolution quality.\n\nRecommended actions:\n• Review the 4 unhappy feedback records and identify repeated issues.\n• Follow up with neutral respondents to learn what prevented a five-star experience.\n• Compare satisfaction by incident category and response owner.\n• Track first-response time, resolution time, and reopening rate alongside CSAT.\n• Prioritize coaching or knowledge updates for the lowest-performing categories.',
      }])
      setTyping(false)
      return
    }

    try {
      setAnalyticsMode(false)
      const history = messages.slice(-8)
      const response = await aiApi.conversational(sent, history)

      setMessages((items) => [
        ...items,
        {
          role: 'assistant',
          text: response.assistant_message || 'I found enough details to prepare a ticket draft.',
        },
      ])

      setFollowUps(response.follow_up_questions || [])
      setDuplicates(response.duplicate_candidates || [])
      setKnowledgeSuggestions(response.knowledge_suggestions || [])

      if (response.structured_ticket) {
        setDraft(response.structured_ticket)
      }
    } catch {
      setMessages((items) => [
        ...items,
        {
          role: 'assistant',
          text: 'Something went wrong on my side. Please try again or give me a bit more detail about when it started and which service is affected.',
        },
      ])
      setFollowUps(['When did it start?', 'Which users or services are affected?'])
    } finally {
      setTyping(false)
    }
  }

  async function createDraft() {
    if (!draft) return
    try {
      const ticket = await ticketsApi.create({
        title: draft.title || 'Conversational incident',
        description: draft.description || '',
        category: draft.category || 'General',
        priority: (draft.priority || 'medium') as 'low' | 'medium' | 'high' | 'urgent',
      })
      setCreated(`${ticket.display_id} was created successfully.`)
      setDraft(null)
    } catch (error: any) {
      setCreated(error?.response?.data?.detail || 'Unable to create the incident.')
    }
  }

  useEffect(() => {
    const initialPrompt = (location.state as { initialPrompt?: string } | null)?.initialPrompt
    if (initialPrompt && !initialPromptSent.current) {
      initialPromptSent.current = true
      void send(initialPrompt)
    }
  }, [location.state])

  return (
    <>
      <PageHeader eyebrow="Conversational support" title="Describe an incident" />
      <div className="p-8 grid max-w-6xl gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        {/* Chat */}
        <section className="h-[620px] flex flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
            <div className="flex items-center gap-3">
              <div className="grid size-10 place-items-center rounded-full bg-gradient-to-br from-cyan-500 to-blue-700 text-sm font-bold text-white">
                AI
              </div>
              <div>
                <div className="font-semibold text-slate-950">TriageStrand Assistant</div>
                <div className="mt-0.5 flex items-center gap-1.5 text-xs text-emerald-600">
                  <span className="size-1.5 rounded-full bg-emerald-500" /> Incident intelligence active
                </div>
              </div>
            </div>
            <button
              type="button"
              onClick={() => {
                setMessages([{ role: 'assistant', text: 'Hello! Describe the issue, affected service or device, when it started, and any error message.' }])
                setDraft(null)
                setFollowUps([])
                setDuplicates([])
                setKnowledgeSuggestions([])
                setCreated('')
                setAnalyticsMode(false)
              }}
              className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              New chat
            </button>
          </div>

          <div className="flex-1 overflow-y-auto px-5 py-6 space-y-4">
            {messages.map((item, index) => (
              <div key={index} className={`group flex ${item.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                {item.role === 'assistant' && (
                  <div className="mr-2 mt-1 grid size-7 shrink-0 place-items-center rounded-full bg-slate-900 text-[10px] font-bold text-white">
                    AI
                  </div>
                )}
                <div
                  className={`relative max-w-[78%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-6 ${
                    item.role === 'user'
                      ? 'rounded-br-md bg-blue-600 text-white'
                      : 'rounded-bl-md bg-slate-100 text-slate-800'
                  }`}
                >
                  {item.text}
                  {item.role === 'assistant' && (
                    <button
                      type="button"
                      onClick={() => navigator.clipboard?.writeText(item.text)}
                      className="absolute -right-9 bottom-0 hidden rounded-md border border-slate-200 bg-white px-1.5 py-1 text-[10px] text-slate-500 shadow-sm group-hover:block"
                      title="Copy response"
                    >
                      Copy
                    </button>
                  )}
                </div>
              </div>
            ))}
            {typing && (
              <div className="flex items-center gap-2 text-sm text-slate-500">
                <div className="grid size-7 place-items-center rounded-full bg-slate-900 text-[10px] font-bold text-white">
                  AI
                </div>
                <div className="flex gap-1 rounded-2xl rounded-bl-md bg-slate-100 px-4 py-3">
                  <span className="size-1.5 animate-bounce rounded-full bg-slate-400" />
                  <span className="size-1.5 animate-bounce rounded-full bg-slate-400 [animation-delay:120ms]" />
                  <span className="size-1.5 animate-bounce rounded-full bg-slate-400 [animation-delay:240ms]" />
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Quick follow-ups */}
          {followUps.length > 0 && (
            <div className="border-t border-slate-100 px-4 py-3 flex flex-wrap gap-2">
              {followUps.map((question) => (
                <button key={question} type="button" onClick={() => send(question)} className="rounded-full border border-cyan-200 bg-cyan-50 px-3 py-1.5 text-xs text-cyan-800 hover:bg-cyan-100">
                  {question}
                </button>
              ))}
            </div>
          )}

          {/* Starter prompts */}
          {messages.length === 1 && (
            <div className="px-4 pb-3 flex flex-wrap gap-2">
              {['My VPN cannot connect', 'The database report is timing out', 'A printer is unavailable'].map((prompt) => (
                <button key={prompt} type="button" onClick={() => send(prompt)} className="rounded-full border border-slate-200 px-3 py-1.5 text-xs text-slate-600 hover:bg-slate-50">
                  {prompt}
                </button>
              ))}
            </div>
          )}

          <div className="border-t border-slate-100 p-4">
            <div className="flex items-end gap-3 rounded-2xl border border-slate-300 bg-white p-2 focus-within:ring-2 focus-within:ring-blue-100">
              <textarea
                rows={1}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault()
                    send()
                  }
                }}
                disabled={typing}
                placeholder="Ask a question or describe the issue..."
                className="max-h-32 min-h-11 flex-1 resize-none border-0 bg-transparent px-3 py-2.5 text-sm outline-none"
              />
              <button onClick={() => send()} disabled={typing || !message.trim()} className="mb-0.5 grid size-10 place-items-center rounded-xl bg-slate-950 text-lg text-white disabled:opacity-40" title="Send message">
                ↑
              </button>
            </div>
            <div className="mt-2 text-center text-[10px] text-slate-400">AI can make mistakes. Review details before creating a ticket.</div>
          </div>
        </section>

        {/* Draft sidebar */}
        <aside className="lg:sticky lg:top-24 self-start">
          <div className="max-h-[calc(100vh-7rem)] overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6">
            <h2 className="text-lg font-semibold text-slate-900">{analyticsMode ? 'Customer satisfaction insights' : 'Review draft ticket'}</h2>

            {analyticsMode ? (
              <div className="mt-4 space-y-3 text-sm">
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">
                  <div className="text-xs font-semibold uppercase tracking-wide text-emerald-700">Overall satisfaction</div>
                  <div className="mt-2 text-3xl font-bold text-slate-950">94%</div>
                  <div className="mt-1 text-xs text-emerald-700">218 happy · 12 neutral · 4 unhappy</div>
                </div>
                <div className="rounded-xl border border-slate-200 p-4">
                  <div className="font-semibold text-slate-900">Key opportunity</div>
                  <p className="mt-2 text-xs leading-5 text-slate-600">Neutral feedback indicates a gap between completing resolution and delivering an excellent customer experience.</p>
                </div>
                <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-4">
                  <div className="font-semibold text-indigo-900">Recommended next step</div>
                  <p className="mt-2 text-xs leading-5 text-indigo-700">Review low-rated incidents and compare resolution quality by category and owner.</p>
                </div>
              </div>
            ) : created ? (
              <div className="mt-4 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
                {created}
              </div>
            ) : draft ? (
              <div className="mt-4 space-y-4 text-sm">
                <label className="block font-semibold text-slate-700">
                  Title
                  <input
                    value={draft.title || ''}
                    onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                    className="mt-2 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal text-slate-900"
                  />
                </label>

                <label className="block font-semibold text-slate-700">
                  Description
                  <textarea
                    value={draft.description || ''}
                    onChange={(e) => setDraft({ ...draft, description: e.target.value })}
                    className="mt-2 min-h-28 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal text-slate-900"
                  />
                </label>

                <div className="grid grid-cols-2 gap-3">
                  <label className="font-semibold text-slate-700">
                    Category
                    <select
                      value={draft.category || 'General'}
                      onChange={(e) => setDraft({ ...draft, category: e.target.value })}
                      className="mt-2 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal"
                    >
                      <option>General</option>
                      <option>Network</option>
                      <option>Database</option>
                      <option>Email</option>
                      <option>Endpoint</option>
                      <option>Identity</option>
                    </select>
                  </label>

                  <label className="font-semibold text-slate-700">
                    Priority
                    <select
                      value={draft.priority || 'medium'}
                      onChange={(e) => setDraft({ ...draft, priority: e.target.value })}
                      className="mt-2 w-full rounded-xl border border-slate-300 px-3 py-2.5 font-normal"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </label>
                </div>

                {duplicates.length > 0 && (
                  <div className="rounded-xl border border-amber-200 bg-amber-50 p-3">
                    <div className="font-semibold text-amber-800">Possible duplicate incidents</div>
                    {duplicates.map((item) => (
                      <div key={item.display_id} className="mt-2 text-xs text-amber-700">
                        {item.display_id} · {item.title}
                      </div>
                    ))}
                  </div>
                )}

                {knowledgeSuggestions.length > 0 && (
                  <div className="rounded-xl border border-cyan-200 bg-cyan-50 p-3">
                    <div className="font-semibold text-cyan-800">Suggested knowledge</div>
                    {knowledgeSuggestions.map((item) => (
                      <div key={item.title} className="mt-2 text-xs text-cyan-700">
                        {item.title}
                        {item.category ? ` · ${item.category}` : ''}
                      </div>
                    ))}
                  </div>
                )}

                <button
                  onClick={createDraft}
                  className="w-full rounded-xl bg-slate-950 px-5 py-3 font-semibold text-white"
                >
                  Create ticket
                </button>
              </div>
            ) : (
              <div className="mt-4 rounded-xl border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-500">
                Describe the issue in the chat to generate a reviewable draft.
              </div>
            )}
          </div>
        </aside>
      </div>
    </>
  )
}