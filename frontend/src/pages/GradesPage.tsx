import { useParams } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import toast from 'react-hot-toast'
import { listStudents } from '../api/students'
import { getGrade, updateGrade } from '../api/tracking'
import Spinner from '../components/Spinner'
import type { Student } from '../types'

function GradeRow({ student, courseId }: { student: Student; courseId: number }) {
  const queryClient = useQueryClient()
  const { data: grade } = useQuery({ queryKey: ['grade', student.id, courseId], queryFn: () => getGrade(student.id, courseId) })
  const [values, setValues] = useState({ partial1: '', partial2: '', final_exam: '' })

  useEffect(() => {
    if (grade) {
      setValues({
        partial1: grade.partial1?.toString() ?? '',
        partial2: grade.partial2?.toString() ?? '',
        final_exam: grade.final_exam?.toString() ?? '',
      })
    }
  }, [grade])

  const average = grade?.average

  const handleBlur = async () => {
    try {
      await updateGrade(student.id, courseId, {
        partial1: values.partial1 === '' ? undefined : Number(values.partial1),
        partial2: values.partial2 === '' ? undefined : Number(values.partial2),
        final_exam: values.final_exam === '' ? undefined : Number(values.final_exam),
      })
      queryClient.invalidateQueries({ queryKey: ['grade', student.id, courseId] })
      toast.success(`Notas de ${student.full_name} guardadas`, { id: `grade-${student.id}` })
    } catch {
      toast.error('No se pudo guardar la nota')
    }
  }

  const cellClass = 'w-20 rounded-md border border-slate-300 px-2 py-1 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500'

  return (
    <tr>
      <td className="px-4 py-2">{student.code} — {student.full_name}</td>
      {(['partial1', 'partial2', 'final_exam'] as const).map((field) => (
        <td key={field} className="px-4 py-2">
          <input
            type="number" min={0} max={20} step={0.1}
            className={cellClass}
            value={values[field]}
            onChange={(e) => setValues({ ...values, [field]: e.target.value })}
            onBlur={handleBlur}
          />
        </td>
      ))}
      <td className="px-4 py-2 font-semibold">{average ?? '—'}</td>
    </tr>
  )
}

export default function GradesPage() {
  const { id } = useParams()
  const courseId = Number(id)
  const { data: students, isLoading } = useQuery({ queryKey: ['students'], queryFn: listStudents })

  if (isLoading || !students) return <Spinner />

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-2xl font-semibold text-slate-900">Registro de notas</h1>
        <p className="text-sm text-slate-500">Promedio = P1×30% + P2×30% + Final×40%. Se guarda al salir del campo.</p>
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              <th className="px-4 py-3">Estudiante</th>
              <th className="px-4 py-3">Parcial 1</th>
              <th className="px-4 py-3">Parcial 2</th>
              <th className="px-4 py-3">Final</th>
              <th className="px-4 py-3">Promedio</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {students.map((s) => <GradeRow key={s.id} student={s} courseId={courseId} />)}
          </tbody>
        </table>
      </div>
    </div>
  )
}
