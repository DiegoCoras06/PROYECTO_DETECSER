import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { getStudentHistory } from '../api/students'
import { calculateRisk, getRiskHistory } from '../api/risk'
import Spinner from '../components/Spinner'
import Badge from '../components/Badge'
import Button from '../components/Button'
import Table from '../components/Table'
import type { AttendanceRecord, Grade, RiskPrediction } from '../types'

type Tab = 'history' | 'risk'

export default function StudentDetailPage() {
  const { id } = useParams()
  const studentId = Number(id)
  const [tab, setTab] = useState<Tab>('history')
  const queryClient = useQueryClient()

  const { data: history, isLoading } = useQuery({
    queryKey: ['student-history', studentId],
    queryFn: () => getStudentHistory(studentId),
  })

  const { data: riskHistory } = useQuery({
    queryKey: ['risk-history', studentId],
    queryFn: () => getRiskHistory(studentId),
    enabled: tab === 'risk',
  })

  const recalcMutation = useMutation({
    mutationFn: () => calculateRisk(studentId),
    onSuccess: () => {
      toast.success('Riesgo recalculado')
      queryClient.invalidateQueries({ queryKey: ['risk-history', studentId] })
      queryClient.invalidateQueries({ queryKey: ['students'] })
    },
    onError: () => toast.error('No se pudo calcular el riesgo'),
  })

  if (isLoading || !history) return <Spinner />

  const latest = riskHistory?.[0]

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900">{history.student.full_name}</h1>
          <p className="text-sm text-slate-500">{history.student.code} · {history.student.school_name} · Ciclo {history.student.current_cycle}</p>
        </div>
        <Button onClick={() => recalcMutation.mutate()} isLoading={recalcMutation.isPending}>Recalcular riesgo</Button>
      </div>

      <div className="flex gap-2 border-b border-slate-200">
        {(['history', 'risk'] as Tab[]).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-2 text-sm font-medium ${tab === t ? 'border-b-2 border-brand-600 text-brand-700' : 'text-slate-500'}`}
          >
            {t === 'history' ? 'Historial académico' : 'Riesgo'}
          </button>
        ))}
      </div>

      {tab === 'history' && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div>
            <h2 className="mb-2 font-display text-base font-semibold text-slate-900">
              Asistencia ({(history.attendance_rate * 100).toFixed(1)}%)
            </h2>
            <Table<AttendanceRecord>
              keyField={(a) => a.id}
              data={history.attendance}
              columns={[
                { header: 'Fecha', render: (a) => a.date },
                { header: 'Estado', render: (a) => a.status },
              ]}
            />
          </div>
          <div>
            <h2 className="mb-2 font-display text-base font-semibold text-slate-900">Notas</h2>
            <Table<Grade>
              keyField={(g) => g.id}
              data={history.grades}
              columns={[
                { header: 'P1', render: (g) => g.partial1 ?? '—' },
                { header: 'P2', render: (g) => g.partial2 ?? '—' },
                { header: 'Final', render: (g) => g.final_exam ?? '—' },
                { header: 'Promedio', render: (g) => g.average ?? '—' },
                { header: 'Aprobado', render: (g) => (g.is_approved === null ? '—' : g.is_approved ? 'Sí' : 'No') },
              ]}
            />
          </div>
        </div>
      )}

      {tab === 'risk' && (
        <div className="flex flex-col gap-4">
          {latest && (
            <div className="flex items-center gap-4 rounded-xl border border-slate-200 bg-white p-5">
              <Badge level={latest.risk_level} />
              <div>
                <p className="text-sm text-slate-500">Probabilidad de deserción</p>
                <p className="text-xl font-semibold text-slate-900">{(latest.probability * 100).toFixed(1)}%</p>
              </div>
            </div>
          )}
          <Table<RiskPrediction>
            keyField={(r) => r.id}
            data={riskHistory ?? []}
            emptyMessage="Sin predicciones registradas"
            columns={[
              { header: 'Fecha', render: (r) => new Date(r.predicted_at).toLocaleString() },
              { header: 'Nivel', render: (r) => <Badge level={r.risk_level} /> },
              { header: 'Probabilidad', render: (r) => `${(r.probability * 100).toFixed(1)}%` },
              { header: 'Promedio', render: (r) => r.grade_average },
              { header: 'Asistencia', render: (r) => `${(r.attendance_rate * 100).toFixed(0)}%` },
            ]}
          />
        </div>
      )}
    </div>
  )
}
