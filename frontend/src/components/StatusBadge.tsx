import { clsx } from 'clsx'

type Status = 'pending' | 'processing' | 'processed' | 'failed' | string

const STATUS_STYLES: Record<string, string> = {
  pending: 'bg-yellow-500/20 text-yellow-300 border-yellow-500/40',
  processing: 'bg-blue-500/20 text-blue-300 border-blue-500/40 animate-pulse',
  processed: 'bg-green-500/20 text-green-300 border-green-500/40',
  failed: 'bg-red-500/20 text-red-300 border-red-500/40',
}

interface StatusBadgeProps {
  status: Status
}

export function StatusBadge({ status }: StatusBadgeProps) {
  return (
    <span
      className={clsx(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium',
        STATUS_STYLES[status] ?? 'bg-slate-500/20 text-slate-300 border-slate-500/40',
      )}
    >
      {status}
    </span>
  )
}
