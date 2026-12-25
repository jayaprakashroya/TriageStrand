import type { ReactNode } from 'react'

interface PageHeaderProps {
  eyebrow: string
  title: string
  action?: ReactNode
}

export function PageHeader({ eyebrow, title, action }: PageHeaderProps) {
  return (
    <header className="border-b border-slate-200 bg-white px-6 py-5 flex items-center justify-between text-slate-950">
      <div>
        <div className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#4F46E5]">{eyebrow}</div>
        <h1 className="mt-1 text-[28px]! font-semibold text-slate-950">{title}</h1>
      </div>
      {action}
    </header>
  )
}
