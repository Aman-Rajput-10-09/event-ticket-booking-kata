import { AlertCircle, CheckCircle2 } from 'lucide-react'

const VARIANTS = {
  error: {
    role: 'alert',
    container: 'border-rose-200 bg-rose-50/90 text-rose-800',
    Icon: AlertCircle,
    iconColor: 'text-rose-600',
  },
  success: {
    role: 'status',
    container: 'border-emerald-200 bg-emerald-50/90 text-emerald-800',
    Icon: CheckCircle2,
    iconColor: 'text-emerald-600',
  },
}

export function Alert({ variant = 'error', children, className = '' }) {
  if (!children) return null
  const config = VARIANTS[variant] ?? VARIANTS.error
  const { Icon } = config

  return (
    <div
      role={config.role}
      className={`flex items-start gap-2.5 rounded-lg border px-4 py-3 text-sm ${config.container} ${className}`}
    >
      <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${config.iconColor}`} aria-hidden="true" />
      <div className="min-w-0 flex-1 leading-relaxed">{children}</div>
    </div>
  )
}
