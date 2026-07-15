import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { listStudents } from '../api/students'
import { registerAttendance } from '../api/tracking'
import Button from '../components/Button'
import Input from '../components/Input'
import Spinner from '../components/Spinner'
import type { AttendanceStatus } from '../types'

const STATUS_OPTIONS: { value: AttendanceStatus; label: string; className: string }[] = [
  { value: 'present', label: 'Presente', className: 'bg-green-50 text-risk-low border-green-300' },
  { value: 'late', label: 'Tardanza', className: 'bg-amber-50 text-risk-medium border-amber-300' },
  { value: 'absent', label: 'Ausente', className: 'bg-red-50 text-risk-high border-red-300' },
]

export default function AttendancePage() {
  const { id } = useParams()
  const courseId = Number(id)
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10))
  const [statuses, setStatuses] = useState<Record<number, AttendanceStatus>>({})

  const { data: students, isLoading } = useQuery({ queryKey: ['students'], queryFn: listStudents })

  const saveMutation = useMutation({
    mutationFn: () => registerAttendance({
      course_id: courseId,
      date,
      records: Object.entries(statuses).map(([student_id, status]) => ({ student_id: Number(student_id), status })),
    }),
    onSuccess: () => toast.success('Asistencia registrada; el riesgo se recalculará automáticamente'),
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'No se pudo registrar la asistencia'),
  })

  if (isLoading || !students) return <Spinner />

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-2xl font-semibold text-slate-900">Registro de asistencia</h1>
        <p className="text-sm text-slate-500">Marca el estado de cada estudiante para la fecha seleccionada</p>
      </div>

      <div className="max-w-xs">
        <Input label="Fecha" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
      </div>

      <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
            <tr><th className="px-4 py-3">Estudiante</th><th className="px-4 py-3">Estado</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {students.map((s) => (
              <tr key={s.id}>
                <td className="px-4 py-3">{s.code} — {s.full_name}</td>
                <td className="px-4 py-3">
                  <div className="flex gap-2">
                    {STATUS_OPTIONS.map((opt) => (
                      <button
                        key={opt.value}
                        onClick={() => setStatuses({ ...statuses, [s.id]: opt.value })}
                        className={`rounded-full border px-3 py-1 text-xs font-medium ${
                          statuses[s.id] === opt.value ? opt.className : 'border-slate-200 text-slate-500'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Button onClick={() => saveMutation.mutate()} isLoading={saveMutation.isPending} className="self-start">
        Guardar asistencia
      </Button>
    </div>
  )
}
