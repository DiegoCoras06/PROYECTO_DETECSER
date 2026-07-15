import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { ShieldCheck, ShieldAlert, Flame, AlertTriangle, CheckCircle2, Clock, Filter, User } from 'lucide-react'
import { listAlerts, manageAlert } from '@/api/alerts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import type { Alert as AlertType, RiskLevel } from '@/types'

const RISK_META: Record<RiskLevel, {
  label: string; color: string; bg: string; border: string
  badgeBg: string; Icon: typeof ShieldCheck; scoreColor: string; shadow: string
}> = {
  low:    { label:'Bajo',  color:'text-emerald-700', bg:'bg-clay-green', border:'border-emerald-200/80', badgeBg:'bg-clay-green text-emerald-800', Icon:ShieldCheck, scoreColor:'bg-emerald-500', shadow:'shadow-clay-green' },
  medium: { label:'Medio', color:'text-amber-700',   bg:'bg-clay-amber', border:'border-amber-200/80',  badgeBg:'bg-clay-amber text-amber-800',  Icon:ShieldAlert, scoreColor:'bg-amber-500',  shadow:'shadow-clay-amber' },
  high:   { label:'Alto',  color:'text-red-700',     bg:'bg-clay-red',   border:'border-red-200/80',    badgeBg:'bg-clay-red text-red-800',      Icon:Flame,       scoreColor:'bg-red-500',    shadow:'shadow-clay-red' },
}

type FilterLevel  = 'all' | RiskLevel
type FilterStatus = 'all' | 'pending' | 'managed'

function ScoreGauge({ score, level }: { score: number; level: RiskLevel }) {
  const m = RISK_META[level]
  return (
    <div className={cn('flex flex-col items-center justify-center rounded-2xl p-3 min-w-[76px] border-2 border-white/70', m.bg, m.shadow)}>
      <span className={cn('text-3xl font-extrabold tabular-nums leading-none', m.color)}>{score}</span>
      <span className={cn('text-[9px] font-bold uppercase tracking-widest mt-0.5', m.color)}>score</span>
      <div className="mt-2 h-2 w-12 rounded-full bg-white/60 overflow-hidden border border-white/80">
        <div className={cn('h-full rounded-full', m.scoreColor)} style={{ width:`${score}%` }} />
      </div>
    </div>
  )
}

function AlertCard({ alert, onManage }: { alert: AlertType; onManage: (a: AlertType) => void }) {
  const m = RISK_META[alert.risk_level]
  const isManaged = alert.is_managed

  return (
    <div className={cn(
      'rounded-2xl border-2 transition-all duration-150',
      'hover:-translate-y-0.5',
      isManaged
        ? 'bg-white/70 border-slate-200/60 shadow-clay-sm opacity-70'
        : [m.bg, m.border, m.shadow].join(' '),
    )}>
      <div className="p-4">
        <div className="flex gap-4">
          {alert.score != null && !isManaged && (
            <ScoreGauge score={alert.score} level={alert.risk_level} />
          )}

          <div className="flex-1 min-w-0">
            {/* Fila: nombre + badges */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <div className={cn('flex h-7 w-7 items-center justify-center rounded-xl border-2 border-white/70 bg-white/60', 'shadow-[2px_2px_0px_rgba(0,0,0,0.06)]')}>
                  <User size={13} className={m.color} />
                </div>
                <span className="font-bold text-slate-900 text-sm">{alert.student_name ?? '—'}</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className={cn('inline-flex items-center gap-1 rounded-xl border-2 px-2.5 py-0.5 text-xs font-bold', m.badgeBg, m.border, 'shadow-[2px_2px_0px_rgba(0,0,0,0.07)]')}>
                  <m.Icon size={11} /> Riesgo {m.label}
                </span>
                {isManaged ? (
                  <span className="inline-flex items-center gap-1 rounded-xl border-2 border-emerald-200/80 bg-clay-green px-2.5 py-0.5 text-xs font-bold text-emerald-700 shadow-[2px_2px_0px_rgba(16,185,129,0.15)]">
                    <CheckCircle2 size={11} /> Gestionada
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-xl border-2 border-amber-200/80 bg-clay-amber px-2.5 py-0.5 text-xs font-bold text-amber-700 shadow-[2px_2px_0px_rgba(217,119,6,0.15)]">
                    <Clock size={11} /> Pendiente
                  </span>
                )}
              </div>
            </div>

            <Separator className="my-2.5 bg-white/50" />

            {/* Razón */}
            {alert.reason ? (
              <div className="flex items-start gap-1.5 mb-2">
                <AlertTriangle size={13} className={cn('mt-0.5 flex-shrink-0', m.color)} />
                <p className="text-sm text-slate-700">{alert.reason}</p>
              </div>
            ) : (
              <p className="text-sm text-slate-700 mb-2">{alert.message}</p>
            )}

            {/* Recomendación */}
            {alert.recommendation && (
              <div className={cn('rounded-xl border-2 border-white/80 bg-white/50 p-2.5 shadow-[inset_2px_2px_4px_rgba(0,0,0,0.04)]')}>
                <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">Acción recomendada</p>
                <p className={cn('text-xs font-bold', m.color)}>{alert.recommendation}</p>
              </div>
            )}

            {/* Observación gestionada */}
            {isManaged && alert.observation && (
              <div className="mt-2 rounded-xl border-2 border-slate-200/60 bg-white/60 p-2.5">
                <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">Observación</p>
                <p className="text-xs text-slate-600 italic">"{alert.observation}"</p>
              </div>
            )}

            {/* Fecha + acción */}
            <div className="mt-3 flex items-center justify-between">
              <span className="text-xs text-muted-foreground">
                {new Date(alert.created_at).toLocaleDateString('es-PE', { day:'2-digit', month:'short', year:'numeric', hour:'2-digit', minute:'2-digit' })}
              </span>
              {!isManaged && (
                <button
                  onClick={() => onManage(alert)}
                  className={cn(
                    'rounded-xl border-2 px-3 py-1 text-xs font-bold transition-all',
                    'bg-white/70 hover:bg-white hover:-translate-y-0.5',
                    m.border, m.color,
                    'shadow-[3px_3px_0px_rgba(0,0,0,0.07)] hover:shadow-[4px_4px_0px_rgba(0,0,0,0.09)]',
                  )}
                >
                  Gestionar alerta
                </button>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function ManageModal({ alert, onClose }: { alert: AlertType; onClose: () => void }) {
  const [observation, setObservation] = useState('')
  const queryClient = useQueryClient()
  const m = RISK_META[alert.risk_level]

  const mutation = useMutation({
    mutationFn: () => manageAlert(alert.id, observation || undefined),
    onSuccess: () => {
      toast.success('Alerta gestionada correctamente')
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard-summary'] })
      onClose()
    },
    onError: () => toast.error('No se pudo actualizar la alerta'),
  })

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm px-4">
      <div className={cn(
        'w-full max-w-md rounded-3xl border-2 border-white/80 bg-white',
        'shadow-clay-xl animate-clay-in',
      )}>
        {/* Header clay coloreado */}
        <div className={cn('rounded-t-3xl border-b-2 border-white/70 p-5', m.bg)}>
          <div className="flex items-center gap-3">
            <div className={cn('flex h-11 w-11 items-center justify-center rounded-2xl border-2 border-white/70 bg-white/60', 'shadow-[3px_3px_0px_rgba(0,0,0,0.07)]')}>
              <m.Icon size={20} className={m.color} />
            </div>
            <div>
              <p className="font-bold text-slate-900">Gestionar alerta</p>
              <p className="text-xs text-muted-foreground">{alert.student_name}</p>
            </div>
          </div>
        </div>

        <div className="p-5">
          {/* Resumen */}
          <div className={cn('rounded-2xl border-2 border-white/70 p-3.5 mb-4', m.bg)}>
            <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">Motivo</p>
            <p className="text-sm text-slate-700">{alert.reason ?? alert.message}</p>
            {alert.recommendation && (
              <>
                <Separator className="my-2 bg-white/50" />
                <p className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-1">Acción sugerida</p>
                <p className={cn('text-sm font-bold', m.color)}>{alert.recommendation}</p>
              </>
            )}
          </div>

          <label className="block text-xs font-bold uppercase tracking-wide text-slate-500 mb-2">
            Observación de la intervención
          </label>
          <textarea
            className={cn(
              'w-full min-h-[88px] rounded-xl border-2 border-white/70 bg-clay-purple/50 px-4 py-3 text-sm',
              'shadow-[inset_3px_3px_6px_rgba(140,130,200,0.18)]',
              'placeholder:text-muted-foreground/70 focus-visible:outline-none',
              'focus-visible:ring-2 focus-visible:ring-brand-400/60 focus-visible:bg-white',
              'resize-none',
            )}
            placeholder="Describe la acción tomada con el estudiante…"
            value={observation}
            onChange={e => setObservation(e.target.value)}
          />

          <div className="flex gap-2 mt-4">
            <Button variant="outline" className="flex-1" onClick={onClose} disabled={mutation.isPending}>
              Cancelar
            </Button>
            <Button variant="brand" className="flex-1" onClick={() => mutation.mutate()} isLoading={mutation.isPending}>
              <CheckCircle2 size={15} />
              Marcar gestionada
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default function AlertsPage() {
  const [selected, setSelected] = useState<AlertType | null>(null)
  const [filterLevel, setFilterLevel] = useState<FilterLevel>('all')
  const [filterStatus, setFilterStatus] = useState<FilterStatus>('pending')

  const { data = [], isLoading } = useQuery({ queryKey: ['alerts'], queryFn: () => listAlerts() })

  const filtered = data.filter(a => {
    const lvl = filterLevel === 'all' || a.risk_level === filterLevel
    const st  = filterStatus === 'all' || (filterStatus === 'pending' && !a.is_managed) || (filterStatus === 'managed' && a.is_managed)
    return lvl && st
  })

  const counts = {
    all: data.length, pending: data.filter(a => !a.is_managed).length, managed: data.filter(a => a.is_managed).length,
    low: data.filter(a => a.risk_level==='low').length, medium: data.filter(a => a.risk_level==='medium').length, high: data.filter(a => a.risk_level==='high').length,
  }

  return (
    <div className="flex flex-col gap-5">
      <div>
        <h1 className="font-display text-2xl font-extrabold text-slate-900">Alertas de riesgo</h1>
        <p className="text-sm text-muted-foreground">Estudiantes que requieren atención o seguimiento académico</p>
      </div>

      {/* Resumen clay por nivel */}
      <div className="grid grid-cols-3 gap-3">
        {(['high','medium','low'] as RiskLevel[]).map(lvl => {
          const m = RISK_META[lvl]
          const cnt = data.filter(a => a.risk_level===lvl && !a.is_managed).length
          const active = filterLevel === lvl
          return (
            <button key={lvl} onClick={() => setFilterLevel(active ? 'all' : lvl)}
              className={cn(
                'flex items-center gap-3 rounded-2xl border-2 p-4 text-left transition-all duration-150',
                'hover:-translate-y-0.5',
                m.bg, m.shadow,
                active ? cn('border-current', m.border, 'ring-2 ring-offset-2', `ring-${lvl === 'high' ? 'red' : lvl === 'medium' ? 'amber' : 'emerald'}-400/50`) : 'border-white/70',
              )}>
              <div className={cn('flex h-11 w-11 items-center justify-center rounded-2xl border-2 border-white/70 bg-white/60', 'shadow-[3px_3px_0px_rgba(0,0,0,0.07)]')}>
                <m.Icon size={22} className={m.color} />
              </div>
              <div>
                <p className={cn('text-3xl font-extrabold', m.color)}>{cnt}</p>
                <p className={cn('text-xs font-bold', m.color)}>Riesgo {m.label}</p>
              </div>
            </button>
          )
        })}
      </div>

      {/* Filtros pill clay */}
      <div className="flex flex-wrap items-center gap-2">
        <Filter size={13} className="text-muted-foreground" />
        <span className="text-xs font-semibold text-muted-foreground">Estado:</span>
        {([['all',`Todas (${counts.all})`],['pending',`Pendientes (${counts.pending})`],['managed',`Gestionadas (${counts.managed})`]] as [FilterStatus,string][]).map(([v,l]) => (
          <button key={v} onClick={() => setFilterStatus(v)}
            className={cn('rounded-xl border-2 px-3 py-1 text-xs font-bold transition-all',
              filterStatus===v ? 'bg-brand-600 border-brand-500/50 text-white shadow-clay-brand' : 'bg-white border-white/80 text-slate-600 shadow-clay-sm hover:-translate-y-0.5 hover:bg-clay-purple')}>
            {l}
          </button>
        ))}
        <span className="ml-1 text-xs font-semibold text-muted-foreground">Nivel:</span>
        {([['all','Todos',null],['high','Alto',RISK_META.high],['medium','Medio',RISK_META.medium],['low','Bajo',RISK_META.low]] as [FilterLevel,string,typeof RISK_META.low|null][]).map(([v,l,meta]) => (
          <button key={v} onClick={() => setFilterLevel(v as FilterLevel)}
            className={cn('rounded-xl border-2 px-3 py-1 text-xs font-bold transition-all',
              filterLevel===v
                ? meta ? cn(meta.badgeBg, meta.border, meta.shadow) : 'bg-brand-600 border-brand-500/50 text-white shadow-clay-brand'
                : 'bg-white border-white/80 text-slate-600 shadow-clay-sm hover:-translate-y-0.5 hover:bg-clay-purple')}>
            {l} ({v==='all'?counts.all:counts[v as RiskLevel]??0})
          </button>
        ))}
      </div>

      {/* Lista */}
      {isLoading ? (
        <div className="flex h-48 items-center justify-center">
          <div className="h-10 w-10 animate-spin rounded-full border-4 border-brand-500 border-t-transparent shadow-clay" />
        </div>
      ) : filtered.length === 0 ? (
        <div className={cn('flex h-48 flex-col items-center justify-center gap-2 rounded-2xl border-2 border-emerald-200/60 bg-clay-green', 'shadow-clay-green')}>
          <ShieldCheck size={32} className="text-emerald-500" />
          <p className="font-bold text-emerald-700">Sin alertas para los filtros seleccionados</p>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {filtered.map(alert => <AlertCard key={alert.id} alert={alert} onManage={setSelected} />)}
        </div>
      )}

      {selected && <ManageModal alert={selected} onClose={() => setSelected(null)} />}
    </div>
  )
}
