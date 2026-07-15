import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { Plus } from 'lucide-react'
import { listUsers, createUser, toggleUser } from '../api/users'
import Table from '../components/Table'
import Button from '../components/Button'
import Modal from '../components/Modal'
import Input from '../components/Input'
import Select from '../components/Select'
import Spinner from '../components/Spinner'
import type { User, UserRole } from '../types'

const ROLE_OPTIONS: { value: UserRole; label: string }[] = [
  { value: 'admin', label: 'Administrador' },
  { value: 'teacher', label: 'Docente' },
  { value: 'student', label: 'Estudiante' },
]

export default function UsersPage() {
  const [isOpen, setIsOpen] = useState(false)
  const [form, setForm] = useState({ email: '', password: '', full_name: '', role: 'student' as UserRole })
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({ queryKey: ['users'], queryFn: listUsers })

  const createMutation = useMutation({
    mutationFn: () => createUser(form),
    onSuccess: () => {
      toast.success('Usuario creado')
      queryClient.invalidateQueries({ queryKey: ['users'] })
      setIsOpen(false)
      setForm({ email: '', password: '', full_name: '', role: 'student' })
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || 'No se pudo crear el usuario'),
  })

  const toggleMutation = useMutation({
    mutationFn: (id: number) => toggleUser(id),
    onSuccess: () => {
      toast.success('Estado actualizado')
      queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })

  if (isLoading) return <Spinner />

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900">Usuarios</h1>
          <p className="text-sm text-slate-500">Gestión de cuentas del sistema</p>
        </div>
        <Button onClick={() => setIsOpen(true)}><Plus size={16} /> Nuevo usuario</Button>
      </div>

      <Table<User>
        keyField={(u) => u.id}
        data={data ?? []}
        columns={[
          { header: 'Nombre', render: (u) => u.full_name },
          { header: 'Correo', render: (u) => u.email },
          { header: 'Rol', render: (u) => ROLE_OPTIONS.find((r) => r.value === u.role)?.label },
          { header: 'Estado', render: (u) => (u.is_active ? 'Activo' : 'Inactivo') },
          {
            header: '',
            render: (u) => (
              <button onClick={() => toggleMutation.mutate(u.id)} className="text-sm font-medium text-brand-600 hover:underline">
                {u.is_active ? 'Desactivar' : 'Activar'}
              </button>
            ),
          },
        ]}
      />

      <Modal isOpen={isOpen} onClose={() => setIsOpen(false)} title="Nuevo usuario">
        <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate() }} className="flex flex-col gap-4">
          <Input label="Nombre completo" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          <Input label="Correo" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <Input label="Contraseña" type="password" required value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
          <Select label="Rol" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value as UserRole })} options={ROLE_OPTIONS} />
          <Button type="submit" isLoading={createMutation.isPending} className="mt-2">Crear usuario</Button>
        </form>
      </Modal>
    </div>
  )
}
