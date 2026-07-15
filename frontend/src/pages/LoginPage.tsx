import { forwardRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import toast from 'react-hot-toast'
import { GraduationCap, Eye, EyeOff, BookOpen, Shield } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import { login, register } from '@/api/auth'
import { useAuthStore } from '@/store/authStore'

// ── Schemas ─────────────────────────────────────────────────────────────────
const loginSchema = z.object({
  email: z.string().email('Correo electrónico inválido'),
  password: z.string().min(6, 'Mínimo 6 caracteres'),
})

const registerSchema = z.object({
  full_name: z.string().min(3, 'Ingresa tu nombre completo'),
  email: z.string().email('Correo electrónico inválido'),
  password: z.string().min(6, 'Mínimo 6 caracteres'),
  confirm_password: z.string(),
  school_name: z.string().min(2, 'Ingresa tu escuela profesional'),
  admission_year: z.coerce.number({ invalid_type_error: 'Año inválido' }).min(2000).max(new Date().getFullYear()),
  current_cycle: z.coerce.number({ invalid_type_error: 'Ciclo inválido' }).min(1).max(10),
  dni: z.string().regex(/^\d{8}$/, 'DNI debe tener 8 dígitos').optional().or(z.literal('')),
  phone: z.string().optional().or(z.literal('')),
}).refine(d => d.password === d.confirm_password, {
  message: 'Las contraseñas no coinciden', path: ['confirm_password'],
})

type LoginForm    = z.infer<typeof loginSchema>
type RegisterForm = z.infer<typeof registerSchema>

// ── Field con forwardRef ─────────────────────────────────────────────────────
interface FieldProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string; error?: string; wrapperClassName?: string
}

const Field = forwardRef<HTMLInputElement, FieldProps>(
  ({ label, error, className, wrapperClassName, type, id, ...props }, ref) => {
    const [show, setShow] = useState(false)
    const isPassword = type === 'password'

    return (
      <div className={cn('flex flex-col gap-1.5', wrapperClassName)}>
        <Label htmlFor={id} className="text-slate-700 font-semibold text-xs uppercase tracking-wide">
          {label}
        </Label>
        <div className="relative">
          <Input
            {...props} ref={ref} id={id}
            type={isPassword ? (show ? 'text' : 'password') : type}
            className={cn(isPassword && 'pr-10', error && 'border-red-300 focus-visible:ring-red-400/50', className)}
          />
          {isPassword && (
            <button
              type="button"
              onClick={() => setShow(v => !v)}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              tabIndex={-1}
            >
              {show ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          )}
        </div>
        {error && <p className="text-xs font-medium text-red-600">{error}</p>}
      </div>
    )
  }
)
Field.displayName = 'Field'

// ── Formulario login ─────────────────────────────────────────────────────────
function LoginForm() {
  const setAuth  = useAuthStore(s => s.setAuth)
  const navigate = useNavigate()
  const { register: reg, handleSubmit, formState: { errors, isSubmitting } } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
  })

  const onSubmit = async (data: LoginForm) => {
    try {
      const res = await login(data.email, data.password)
      setAuth(res.access_token, res.role, res.full_name)
      toast.success(`¡Bienvenido, ${res.full_name}!`)
      navigate('/dashboard')
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'No se pudo iniciar sesión')
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-4">
      <Field label="Correo institucional" id="login-email" type="email"
        placeholder="usuario@unsch.edu.pe" error={errors.email?.message} {...reg('email')} />
      <Field label="Contraseña" id="login-password" type="password"
        placeholder="••••••••" error={errors.password?.message} {...reg('password')} />
      <Button type="submit" variant="brand" size="lg" className="mt-1 w-full" isLoading={isSubmitting}>
        Iniciar sesión
      </Button>
    </form>
  )
}

// ── Formulario registro ──────────────────────────────────────────────────────
function RegisterForm() {
  const setAuth  = useAuthStore(s => s.setAuth)
  const navigate = useNavigate()
  const { register: reg, handleSubmit, formState: { errors, isSubmitting } } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
  })

  const onSubmit = async (data: RegisterForm) => {
    try {
      const res = await register({
        email: data.email, password: data.password, full_name: data.full_name,
        school_name: data.school_name, admission_year: data.admission_year,
        current_cycle: data.current_cycle, dni: data.dni || undefined, phone: data.phone || undefined,
      })
      setAuth(res.access_token, res.role, res.full_name)
      toast.success('¡Cuenta creada exitosamente!')
      navigate('/dashboard')
    } catch (err: any) {
      toast.error(err?.response?.data?.detail || 'No se pudo completar el registro')
    }
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-3">
      <Field label="Nombre completo *" id="reg-name" type="text"
        placeholder="Juan Pérez Quispe" error={errors.full_name?.message} {...reg('full_name')} />
      <div className="grid grid-cols-2 gap-3">
        <Field label="Correo *" id="reg-email" type="email"
          placeholder="usuario@unsch.edu.pe" error={errors.email?.message}
          wrapperClassName="col-span-2" {...reg('email')} />
        <Field label="Contraseña *" id="reg-password" type="password"
          placeholder="••••••••" error={errors.password?.message} {...reg('password')} />
        <Field label="Confirmar *" id="reg-confirm" type="password"
          placeholder="••••••••" error={errors.confirm_password?.message} {...reg('confirm_password')} />
      </div>

      <div className={cn('rounded-xl border-2 border-brand-100/80 bg-clay-purple/60 px-4 py-2')}>
        <p className="text-[11px] font-bold uppercase tracking-widest text-brand-500">Datos académicos</p>
      </div>

      <Field label="Escuela profesional *" id="reg-school" type="text"
        placeholder="Ingeniería de Sistemas" error={errors.school_name?.message} {...reg('school_name')} />
      <div className="grid grid-cols-2 gap-3">
        <Field label="Año de ingreso *" id="reg-year" type="number"
          placeholder="2024" error={errors.admission_year?.message} {...reg('admission_year')} />
        <Field label="Ciclo actual *" id="reg-cycle" type="number"
          placeholder="3" error={errors.current_cycle?.message} {...reg('current_cycle')} />
        <Field label="DNI" id="reg-dni" type="text"
          placeholder="12345678" error={errors.dni?.message} {...reg('dni')} />
        <Field label="Teléfono" id="reg-phone" type="tel"
          placeholder="987654321" error={errors.phone?.message} {...reg('phone')} />
      </div>

      <Button type="submit" variant="brand" size="lg" className="mt-1 w-full" isLoading={isSubmitting}>
        Crear mi cuenta
      </Button>
    </form>
  )
}

// ── Página principal ─────────────────────────────────────────────────────────
export default function LoginPage() {
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-10"
      style={{
        background: 'linear-gradient(135deg, #1e1b4b 0%, #312e81 35%, #4338ca 65%, #6d28d9 100%)',
      }}
    >
      {/* Orbs de fondo clay */}
      <div className="pointer-events-none absolute top-[-10%] left-[-8%] h-80 w-80 rounded-full bg-violet-400/25 blur-3xl" />
      <div className="pointer-events-none absolute bottom-[-8%] right-[-6%] h-96 w-96 rounded-full bg-indigo-400/20 blur-3xl" />
      <div className="pointer-events-none absolute top-1/2 left-1/3 h-64 w-64 rounded-full bg-purple-300/15 blur-3xl" />

      {/* Orbs flotantes decorativos */}
      <div className="pointer-events-none absolute top-16 right-20 h-16 w-16 rounded-full bg-white/10 border-2 border-white/20 shadow-[4px_4px_0px_rgba(255,255,255,0.06)]" />
      <div className="pointer-events-none absolute bottom-32 left-16 h-10 w-10 rounded-full bg-white/8 border border-white/15" />
      <div className="pointer-events-none absolute top-1/3 right-12 h-8 w-8 rounded-2xl bg-white/10 border border-white/20" />

      <div className="relative z-10 w-full max-w-[440px] animate-clay-in">

        {/* Logo institucional clay */}
        <div className="mb-8 flex flex-col items-center gap-4 text-center text-white">
          <div className={cn(
            'flex h-20 w-20 items-center justify-center rounded-3xl',
            'bg-white/15 border-2 border-white/30',
            'shadow-[6px_6px_0px_rgba(255,255,255,0.10)]',
            'backdrop-blur-sm',
          )}>
            <GraduationCap size={40} className="text-white drop-shadow-lg" />
          </div>
          <div>
            <h1 className="font-display text-4xl font-extrabold tracking-tight drop-shadow-md">
              DETECSER
            </h1>
            <p className="mt-1.5 text-sm font-medium text-white/65">
              Universidad Nacional de San Cristóbal de Huamanga
            </p>
          </div>
        </div>

        {/* Card clay principal */}
        <Card className="shadow-clay-xl border-2 border-white/80 bg-white/96 backdrop-blur-sm">
          <CardHeader className="pb-3 pt-6 text-center">
            <CardTitle className="text-xl">Acceso al sistema</CardTitle>
            <CardDescription>Detección temprana de riesgo de deserción estudiantil</CardDescription>
          </CardHeader>

          <CardContent className="pb-6">
            <Tabs defaultValue="login">
              <TabsList className="mb-5 w-full">
                <TabsTrigger value="login">
                  <Shield size={14} />
                  Iniciar sesión
                </TabsTrigger>
                <TabsTrigger value="register">
                  <BookOpen size={14} />
                  Registrarse
                </TabsTrigger>
              </TabsList>

              <TabsContent value="login">
                <LoginForm />
              </TabsContent>

              <TabsContent value="register">
                {/* Aviso clay */}
                <div className={cn(
                  'mb-4 rounded-xl border-2 border-amber-200/80 bg-clay-amber px-4 py-3',
                  'shadow-[3px_3px_0px_rgba(217,119,6,0.18)]',
                )}>
                  <p className="text-xs text-amber-800 leading-relaxed">
                    <span className="font-bold">Solo para estudiantes.</span>{' '}
                    Si eres docente o administrador, solicita tu cuenta al área correspondiente.
                  </p>
                </div>
                <RegisterForm />
              </TabsContent>
            </Tabs>
          </CardContent>
        </Card>

        <p className="mt-6 text-center text-xs text-white/40">
          DETECSER v1.0 · UNSCH — Ayacucho, Perú · {new Date().getFullYear()}
        </p>
      </div>
    </div>
  )
}
