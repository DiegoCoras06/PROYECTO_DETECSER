import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, Legend } from 'recharts'
import { Users, BookOpen, BellRing, TrendingDown, AlertTriangle, ShieldCheck, ShieldAlert, Flame } from 'lucide-react'
import { getDashboardSummary } from '@/api/dashboard'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import type { Alert, RiskLevel } from '@/types'

// ── Meta por nivel ───────────────────────────────────────────────────────────
const RISK_META: Record<RiskLevel, {
  label: string; color: string; bg: string; border: string
  badgeBg: string; Icon: typeof ShieldCheck; scoreColor: string; shadow: string
}> = {
  low: {
    label: 'Bajo', color: 'text-emerald-700', bg: 'bg-clay-green',
    border: 'border-emerald-200/80', badgeBg: 'bg-clay-green text-emerald-800',
    Icon: ShieldCheck, scoreColor: 'bg-emerald-500', shadow: 'shadow-clay-green',
  },
  medium: {
    label: 'Medio', color: 'text-amber-700', bg: 'bg-clay-amber',
    border: 'border-amber-200/80', badgeBg: 'bg-clay-amber text-amber-800',
    Icon: ShieldAlert, scoreColor: 'bg-amber-500', shadow: 'shadow-clay-amber',
  },
  high: {
    label: 'Alto', color: 'text-red-700', bg: 'bg-clay-red',
    border: 'border-red-200/80', badgeBg: 'bg-clay-red text-red-800',
    Icon: Flame, scoreColor: 'bg-red-500', shadow: 'shadow-clay-red',
  },
}

function RiskChip({ level }: { level: RiskLevel }) {
  const m = RISK_META[level]
  return (
    <span className={cn(
      'inline-flex items-center gap-1.5 rounded-xl border-2 px-2.5 py-0.5 text-xs font-bold',
      m.badgeBg, m.border,
      'shadow-[2px_2px_0px_rgba(0,0,0,0.08)]',
    )}>
      <m.Icon size={11} />
      {m.label}
    </span>
  )
}

function AlertRow({ alert, onManage }: { alert: Alert; onManage: () => void }) {
  const m = RISK_META[alert.risk_level]
  return (
    <div className={cn(
      'flex items-start gap-3 rounded-2xl border-2 p-3.5 transition-all duration-150',
      'hover:shadow-clay-sm hover:-translate-y-0.5',
      alert.is_managed
        ? 'bg-slate-50/80 border-slate-200/60 opacity-70'
        : [m.bg, m.border].join(' '),
    )}>
      <div className={cn(
        'mt-0.5 flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-xl border-2',
        'bg-white/60', m.border,
        'shadow-[3px_3px_0px_rgba(0,0,0,0.07)]',
      )}>
        <m.Icon size={17} className={m.color} />
      </div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between gap-2">
          <p className="text-sm font-bold text-slate-900 truncate">
            {alert.student_name ?? '—'}
          </p>
          <div className="flex items-center gap-2 flex-shrink-0">
            <RiskChip level={alert.risk_level} />
            {alert.score != null && (
              <div className="flex items-center gap-1.5 min-w-[72px]">
                <div className="flex-1 h-2 rounded-full bg-white/60 overflow-hidden border border-white/80">
                  <div className={cn('h-full rounded-full transition-all', m.scoreColor)}
                    style={{ width: `${alert.score}%` }} />
                </div>
                <span className={cn('text-xs font-extrabold tabular-nums', m.color)}>{alert.score}</span>
              </div>
            )}
          </div>
        </div>
        {alert.reason && (
          <p className="mt-0.5 text-xs text-slate-500 line-clamp-1">{alert.reason}</p>
        )}
        {alert.recommendation && (
          <p className={cn('mt-1 text-xs font-semibold', m.color)}>→ {alert.recommendation}</p>
        )}
      </div>

      {!alert.is_managed && (
        <button
          onClick={onManage}
          className={cn(
            'flex-shrink-0 rounded-xl border-2 px-2.5 py-1 text-xs font-bold transition-all',
            'bg-white/70 hover:bg-white', m.border, m.color,
            'shadow-[2px_2px_0px_rgba(0,0,0,0.06)] hover:shadow-[3px_3px_0px_rgba(0,0,0,0.08)]',
            'hover:-translate-y-0.5',
          )}
        >
          Gestionar
        </button>
      )}
    </div>
  )
}

export default function DashboardPage() {
  const navigate = useNavigate()
  const { data, isLoading } = useQuery({ queryKey: ['dashboard-summary'], queryFn: getDashboardSummary })

  if (isLoading || !data) {
    return (
      <div className="flex h-64 items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-brand-500 border-t-transparent shadow-clay" />
      </div>
    )
  }

  const dist = data.risk_distribution
  const pieData = [
    { name: 'Bajo',  value: dist.low    ?? 0, color: '#10b981' },
    { name: 'Medio', value: dist.medium ?? 0, color: '#f59e0b' },
    { name: 'Alto',  value: dist.high   ?? 0, color: '#ef4444' },
  ].filter(d => d.value > 0)

  const totalWithRisk = (dist.low ?? 0) + (dist.medium ?? 0) + (dist.high ?? 0)

  const kpis: { label: string; value: number; icon: typeof Users; bg: string; iconColor: string; shadow: string; highlight?: boolean }[] = [
    { label: 'Estudiantes',     value: data.total_students, icon: Users,        bg: 'bg-clay-purple', iconColor: 'text-brand-600', shadow: 'shadow-clay' },
    { label: 'Cursos activos',  value: data.total_courses,  icon: BookOpen,     bg: 'bg-clay-blue',   iconColor: 'text-sky-600',   shadow: 'shadow-[6px_6px_0px_rgba(14,165,233,0.18)]' },
    { label: 'Alertas activas', value: data.active_alerts,  icon: BellRing,     bg: 'bg-clay-amber',  iconColor: 'text-amber-600', shadow: 'shadow-clay-amber', highlight: data.active_alerts > 0 },
    { label: 'Con predicción',  value: totalWithRisk,        icon: TrendingDown, bg: 'bg-clay-red',    iconColor: 'text-rose-600',  shadow: 'shadow-clay-red',   highlight: (dist.high ?? 0) > 0 },
  ]

  return (
    <div className="flex flex-col gap-6">

      {/* Cabecera */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-extrabold text-slate-900">Panel general</h1>
          <p className="text-sm text-muted-foreground">Resumen del riesgo de deserción — semestre 2026-I</p>
        </div>
        <Button variant="brand" size="sm" onClick={() => navigate('/alerts')}>
          <BellRing size={15} />
          Ver todas las alertas
        </Button>
      </div>

      {/* KPI cards clay */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        {kpis.map(({ label, value, icon: Icon, bg, iconColor, shadow, highlight }) => (
          <div key={label} className={cn(
            'rounded-2xl p-5 border-2 border-white/80 transition-all duration-200',
            'hover:-translate-y-1',
            bg, shadow,
            highlight && 'ring-2 ring-amber-400/60',
          )}>
            <div className="flex items-center justify-between">
              <div className={cn(
                'flex h-11 w-11 items-center justify-center rounded-2xl',
                'bg-white/60 border-2 border-white/80',
                'shadow-[3px_3px_0px_rgba(0,0,0,0.06)]',
              )}>
                <Icon size={20} className={iconColor} />
              </div>
              {highlight && <AlertTriangle size={16} className="text-amber-500" />}
            </div>
            <p className="mt-3 text-4xl font-extrabold text-slate-900">{value}</p>
            <p className="text-sm font-bold text-slate-700">{label}</p>
          </div>
        ))}
      </div>

      {/* Gráfico + Alertas */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">

        {/* Gráfico clay */}
        <Card className="lg:col-span-2 bg-clay-purple/60">
          <CardHeader className="pb-2">
            <CardTitle className="text-base text-brand-800">Distribución de riesgo</CardTitle>
          </CardHeader>
          <CardContent>
            {pieData.length === 0 ? (
              <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
                Sin datos de predicción aún
              </div>
            ) : (
              <>
                <ResponsiveContainer width="100%" height={200}>
                  <PieChart>
                    <Pie data={pieData} dataKey="value" nameKey="name"
                      innerRadius={52} outerRadius={82} paddingAngle={5} strokeWidth={3} stroke="white">
                      {pieData.map(e => <Cell key={e.name} fill={e.color} />)}
                    </Pie>
                    <Tooltip contentStyle={{ borderRadius: '12px', fontSize: '12px', border: '2px solid rgba(255,255,255,0.8)', boxShadow: '4px 4px 0px rgba(99,91,199,0.15)' }}
                      formatter={(v: number) => [v, 'Estudiantes']} />
                    <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: '12px', paddingTop: '8px' }} />
                  </PieChart>
                </ResponsiveContainer>

                <Separator className="my-3" />
                <div className="grid grid-cols-3 gap-2 text-center">
                  {(['low','medium','high'] as RiskLevel[]).map(level => {
                    const m = RISK_META[level]
                    const count = dist[level] ?? 0
                    return (
                      <div key={level} className={cn(
                        'rounded-2xl p-2.5 border-2 border-white/70',
                        m.bg, m.shadow,
                      )}>
                        <p className={cn('text-2xl font-extrabold', m.color)}>{count}</p>
                        <p className={cn('text-xs font-bold', m.color)}>{m.label}</p>
                      </div>
                    )
                  })}
                </div>
              </>
            )}
          </CardContent>
        </Card>

        {/* Alertas recientes clay */}
        <Card className="lg:col-span-3">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-base">Alertas recientes</CardTitle>
            <button onClick={() => navigate('/alerts')}
              className="text-xs font-semibold text-brand-600 hover:underline">
              Ver todas →
            </button>
          </CardHeader>
          <CardContent>
            {data.recent_alerts.length === 0 ? (
              <div className="flex h-48 flex-col items-center justify-center gap-2 rounded-2xl bg-clay-green/60 border-2 border-emerald-200/60 text-sm text-emerald-700 font-semibold">
                <ShieldCheck size={28} className="text-emerald-500" />
                No hay alertas recientes
              </div>
            ) : (
              <div className="flex flex-col gap-2">
                {data.recent_alerts.map(alert => (
                  <AlertRow key={alert.id} alert={alert} onManage={() => navigate('/alerts')} />
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
