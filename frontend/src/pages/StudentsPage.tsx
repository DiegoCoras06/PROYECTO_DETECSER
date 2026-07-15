import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search } from 'lucide-react'
import { listStudents } from '../api/students'
import Table from '../components/Table'
import Input from '../components/Input'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import type { Student } from '../types'

export default function StudentsPage() {
  const [search, setSearch] = useState('')
  const navigate = useNavigate()
  const { data, isLoading } = useQuery({ queryKey: ['students'], queryFn: listStudents })

  const filtered = useMemo(() => {
    if (!data) return []
    const q = search.toLowerCase()
    return data.filter((s) => s.full_name?.toLowerCase().includes(q) || s.code.toLowerCase().includes(q))
  }, [data, search])

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold text-slate-900">Estudiantes</h1>
          <p className="text-sm text-slate-500">Lista de estudiantes matriculados y su nivel de riesgo</p>
        </div>
      </div>

      <div className="relative max-w-sm">
        <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
        <Input placeholder="Buscar por nombre o código" className="pl-9" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      {isLoading ? <Spinner /> : (
        <Table<Student>
          keyField={(s) => s.id}
          data={filtered}
          columns={[
            { header: 'Código', render: (s) => s.code },
            { header: 'Nombre', render: (s) => s.full_name },
            { header: 'Escuela', render: (s) => s.school_name },
            { header: 'Ciclo', render: (s) => s.current_cycle },
            { header: 'Riesgo', render: (s) => (s.latest_risk_level ? <Badge level={s.latest_risk_level} /> : <span className="text-slate-400">Sin calcular</span>) },
            {
              header: '',
              render: (s) => (
                <button onClick={() => navigate(`/students/${s.id}`)} className="text-sm font-medium text-brand-600 hover:underline">
                  Ver detalle
                </button>
              ),
            },
          ]}
        />
      )}
    </div>
  )
}
