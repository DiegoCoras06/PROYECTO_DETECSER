import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import toast from 'react-hot-toast'
import { Plus, Users as UsersIcon } from 'lucide-react'
import { listCourses, createCourse, enrollStudent } from '../api/courses'
import { listStudents } from '../api/students'
import Table from '../components/Table'
import Button from '../components/Button'
import Modal from '../components/Modal'
import Input from '../components/Input'
import Select from '../components/Select'
import Spinner from '../components/Spinner'
import { useAuthStore } from '../store/authStore'
import type { Course } from '../types'

export default function CoursesPage() {
  const role = useAuthStore((s) => s.role)
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [isCreateOpen, setIsCreateOpen] = useState(false)
  const [enrollCourse, setEnrollCourse] = useState<Course | null>(null)
  const [form, setForm] = useState({ code: '', name: '', credits: '4', semester: '2026-I' })
  const [selectedStudent, setSelectedStudent] = useState('')

  const { data: courses, isLoading } = useQuery({ queryKey: ['courses'], queryFn: listCourses })
  const { data: students } = useQuery({ queryKey: ['students'], queryFn: listStudents, enabled: !!enrollCourse })

  const createMutation = useMutation({
    mutationFn: () => createCourse({ ...form, credits: Number(form.credits) }),
    onSuccess: () => {
      toast.success('Curso creado')
      queryClient.invalidateQueries({ queryKey: ['courses'] })
      setIsCreateOpen(false)
      setForm({ code: '', name: '', credits: '4', semester: '2026-I' })
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'No se pudo crear el curso'),
  })

  const enrollMutation = useMutation({
    mutationFn: () => enrollStudent(enrollCourse!.id, Number(selectedStudent)),
    onSuccess: () => {
      toast.success('Estudiante matriculado')
      setEnrollCourse(null)
      setSelectedStudent('')
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'No se pudo matricular'),
  })

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900">Cursos</h1>
          <p className="text-sm text-slate-500">Cursos del semestre actual</p>
        </div>
        {role === 'admin' && (
          <Button onClick={() => setIsCreateOpen(true)}><Plus size={16} /> Nuevo curso</Button>
        )}
      </div>

      {isLoading ? <Spinner /> : (
        <Table<Course>
          keyField={(c) => c.id}
          data={courses ?? []}
          columns={[
            { header: 'Código', render: (c) => c.code },
            { header: 'Nombre', render: (c) => c.name },
            { header: 'Créditos', render: (c) => c.credits },
            { header: 'Docente', render: (c) => c.teacher_name || '—' },
            {
              header: '',
              render: (c) => (
                <div className="flex gap-3">
                  <button onClick={() => navigate(`/courses/${c.id}/attendance`)} className="text-sm font-medium text-brand-600 hover:underline">Asistencia</button>
                  <button onClick={() => navigate(`/courses/${c.id}/grades`)} className="text-sm font-medium text-brand-600 hover:underline">Notas</button>
                  {role === 'admin' && (
                    <button onClick={() => setEnrollCourse(c)} className="flex items-center gap-1 text-sm font-medium text-brand-600 hover:underline">
                      <UsersIcon size={14} /> Matricular
                    </button>
                  )}
                </div>
              ),
            },
          ]}
        />
      )}

      <Modal isOpen={isCreateOpen} onClose={() => setIsCreateOpen(false)} title="Nuevo curso">
        <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate() }} className="flex flex-col gap-4">
          <Input label="Código" required value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} />
          <Input label="Nombre" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <Input label="Créditos" type="number" required value={form.credits} onChange={(e) => setForm({ ...form, credits: e.target.value })} />
          <Input label="Semestre" required value={form.semester} onChange={(e) => setForm({ ...form, semester: e.target.value })} />
          <Button type="submit" isLoading={createMutation.isPending} className="mt-2">Guardar curso</Button>
        </form>
      </Modal>

      <Modal isOpen={!!enrollCourse} onClose={() => setEnrollCourse(null)} title={`Matricular en ${enrollCourse?.name ?? ''}`}>
        <form onSubmit={(e) => { e.preventDefault(); enrollMutation.mutate() }} className="flex flex-col gap-4">
          <Select
            label="Estudiante"
            required
            value={selectedStudent}
            onChange={(e) => setSelectedStudent(e.target.value)}
            options={[{ value: '', label: 'Seleccione…' }, ...(students ?? []).map((s) => ({ value: String(s.id), label: `${s.code} — ${s.full_name}` }))]}
          />
          <Button type="submit" isLoading={enrollMutation.isPending} className="mt-2">Matricular</Button>
        </form>
      </Modal>
    </div>
  )
}
