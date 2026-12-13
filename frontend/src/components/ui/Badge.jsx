const VARIANT_CLASSES = {
  slate: 'bg-slate-100 text-slate-700 ring-slate-200/70',
  indigo: 'bg-indigo-50 text-indigo-700 ring-indigo-200/70',
  emerald: 'bg-emerald-50 text-emerald-700 ring-emerald-200/70',
  rose: 'bg-rose-50 text-rose-700 ring-rose-200/70',
}

export function Badge({ variant = 'slate', children, className = '' }) {
  const styles = VARIANT_CLASSES[variant] ?? VARIANT_CLASSES.slate
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${styles} ${className}`}
    >
      {children}
    </span>
  )
}
