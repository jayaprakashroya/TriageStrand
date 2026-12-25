import { useEffect, useRef, useState } from 'react'
import { analyticsApi } from '../api/analytics'
import type { Notification } from '../types/models'

export function NotificationBell() {
  const demoNotifications: Notification[] = [
    { id: 'n1', event_type: 'sla_risk', title: 'SLA risk: SD-00002', body: 'The finance database incident is approaching its resolution deadline.', payload: {}, is_read: false, created_at: new Date().toISOString() },
    { id: 'n2', event_type: 'ticket_assigned', title: 'Incident assigned', body: 'SD-00001 has been assigned to Alex Agent.', payload: {}, is_read: false, created_at: new Date().toISOString() },
    { id: 'n3', event_type: 'comment', title: 'New requester reply', body: 'Jordan Employee added information to SD-00004.', payload: {}, is_read: true, created_at: new Date().toISOString() },
  ]
  const [notifications, setNotifications] = useState<Notification[]>(demoNotifications)
  const [open, setOpen] = useState(false)
  const unread = notifications.filter((notification) => !notification.is_read).length
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    analyticsApi.notifications().then((items) => { if (items.length) setNotifications(items) }).catch(() => undefined)
  }, [])

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (ref.current && !ref.current.contains(event.target as Node)) setOpen(false)
    }
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('mousedown', handleClickOutside)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [ref])

  async function markRead() {
    await analyticsApi.markNotificationsRead().catch(() => undefined)
    setNotifications((items) => items.map((item) => ({ ...item, is_read: true })))
  }

  return (
    <div className="relative" ref={ref}>
      <button type="button" onClick={() => setOpen((value) => !value)} className="relative grid size-9 place-items-center rounded-md border border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50" aria-label="Notifications" aria-expanded={open}>
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></svg>
        {unread > 0 && <span className="absolute -right-1.5 -top-1.5 grid size-4 place-items-center rounded-full bg-sky-700 font-mono text-[9px] tabular-nums text-white">{unread}</span>}
      </button>
      {open && (
        <div role="dialog" aria-label="Notifications" className="absolute right-0 top-full z-50 mt-2 w-72 overflow-hidden rounded-md border border-zinc-200 bg-white shadow-xl">
          <div className="flex items-center justify-between border-b border-zinc-100 px-3 py-2.5"><span className="text-xs font-semibold text-zinc-700">Recent activity</span><div className="flex items-center gap-2"><button type="button" onClick={markRead} className="text-[11px] font-semibold text-sky-700">Mark all read</button><button type="button" onClick={() => setOpen(false)} className="grid size-6 place-items-center rounded-md text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700" aria-label="Close notifications">×</button></div></div>
          <div className="max-h-80 overflow-y-auto p-2">{notifications.map((item) => <div key={item.id} className={`rounded-md px-3 py-3 ${item.is_read ? '' : 'bg-sky-50'}`}><div className="text-sm font-semibold text-zinc-900">{item.title}</div><p className="mt-1 text-xs leading-5 text-zinc-500">{item.body}</p></div>)}</div>
        </div>
      )}
    </div>
  )
}
