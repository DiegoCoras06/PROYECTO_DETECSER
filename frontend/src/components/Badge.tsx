import type { RiskLevel } from '../types'

const styles: Record<RiskLevel, string> = {
  low: 'bg-green-50 text-risk-low border-green-200',
  medium: 'bg-amber-50 text-risk-medium border-amber-200',
  high: 'bg-red-50 text-risk-high border-red-200',
}

const labels: Record<RiskLevel, string> = { low: 'Bajo', medium: 'Medio', high: 'Alto' }

export default function Badge({ level }: { level: RiskLevel }) {
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${styles[level]}`}>
      {labels[level]}
    </span>
  )
}
