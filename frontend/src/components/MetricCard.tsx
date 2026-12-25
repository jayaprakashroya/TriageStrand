export function MetricCard({ label, value }: { label: string; value: string | number }) {
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-[0_1px_2px_rgba(15,23,42,.03)]">
      <div className="text-xs font-medium text-slate-500">{label}</div>
      <div className="mt-2 text-[28px] leading-none font-semibold text-slate-950">{value}</div>
    </article>
  )
}
