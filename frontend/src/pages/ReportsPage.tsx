import { useState } from 'react'
import toast from 'react-hot-toast'
import { FileText, FileSpreadsheet } from 'lucide-react'
import Button from '../components/Button'
import { downloadAtRiskReport } from '../api/reports'

export default function ReportsPage() {
  const [loadingFormat, setLoadingFormat] = useState<'pdf' | 'xlsx' | null>(null)

  const handleDownload = async (format: 'pdf' | 'xlsx') => {
    setLoadingFormat(format)
    try {
      await downloadAtRiskReport(format)
    } catch {
      toast.error('No se pudo generar el reporte (¿hay estudiantes en riesgo registrados?)')
    } finally {
      setLoadingFormat(null)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-2xl font-semibold text-slate-900">Reportes</h1>
        <p className="text-sm text-slate-500">Exporta el listado de estudiantes en riesgo medio o alto</p>
      </div>

      <div className="flex max-w-md flex-col gap-4 rounded-xl border border-slate-200 bg-white p-6">
        <p className="text-sm text-slate-600">
          El reporte incluye código, nombre, nivel de riesgo, probabilidad, promedio de notas y asistencia.
        </p>
        <div className="flex gap-3">
          <Button onClick={() => handleDownload('pdf')} isLoading={loadingFormat === 'pdf'}>
            <FileText size={16} /> Descargar PDF
          </Button>
          <Button variant="secondary" onClick={() => handleDownload('xlsx')} isLoading={loadingFormat === 'xlsx'}>
            <FileSpreadsheet size={16} /> Descargar Excel
          </Button>
        </div>
      </div>
    </div>
  )
}
