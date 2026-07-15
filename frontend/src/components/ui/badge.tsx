import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const badgeVariants = cva(
  'inline-flex items-center rounded-xl border-2 px-2.5 py-0.5 text-xs font-bold transition-colors',
  {
    variants: {
      variant: {
        default:     'border-brand-200/60 bg-brand-100 text-brand-800',
        secondary:   'border-slate-200/60 bg-slate-100 text-slate-700',
        destructive: 'border-red-200/60 bg-red-100 text-red-700',
        outline:     'border-border text-foreground bg-white',
        // Risk levels con estilo clay
        low:    'border-emerald-200/80 bg-clay-green text-emerald-800 shadow-[2px_2px_0px_rgba(16,185,129,0.20)]',
        medium: 'border-amber-200/80  bg-clay-amber  text-amber-800  shadow-[2px_2px_0px_rgba(217,119,6,0.20)]',
        high:   'border-red-200/80    bg-clay-red    text-red-800    shadow-[2px_2px_0px_rgba(220,38,38,0.20)]',
      },
    },
    defaultVariants: { variant: 'default' },
  },
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <div className={cn(badgeVariants({ variant }), className)} {...props} />
}

export { Badge, badgeVariants }
