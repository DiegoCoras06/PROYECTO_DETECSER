import * as React from 'react'
import { Slot } from '@radix-ui/react-slot'
import { cva, type VariantProps } from 'class-variance-authority'
import { cn } from '@/lib/utils'

const buttonVariants = cva(
  [
    'inline-flex items-center justify-center gap-2 whitespace-nowrap',
    'rounded-xl text-sm font-semibold',
    'border-2 border-white/40',
    'transition-all duration-150 active:translate-y-0.5 active:shadow-none',
    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
    'disabled:pointer-events-none disabled:opacity-50',
  ].join(' '),
  {
    variants: {
      variant: {
        default:
          'bg-primary text-primary-foreground shadow-clay-brand border-primary/30 hover:-translate-y-0.5 hover:shadow-[8px_8px_0px_0px_rgba(67,56,202,0.35)]',
        brand:
          'bg-gradient-to-br from-brand-500 to-brand-700 text-white shadow-clay-brand border-brand-400/30 hover:-translate-y-0.5 hover:shadow-[8px_8px_0px_0px_rgba(67,56,202,0.40)]',
        destructive:
          'bg-red-100 text-red-700 shadow-clay-red border-red-200/60 hover:-translate-y-0.5',
        outline:
          'bg-white border-2 border-border text-foreground shadow-clay-sm hover:-translate-y-0.5 hover:bg-clay-purple',
        secondary:
          'bg-clay-purple text-brand-700 border-brand-100/60 shadow-clay-sm hover:-translate-y-0.5',
        ghost:
          'border-transparent shadow-none hover:bg-clay-purple hover:text-brand-700',
        link:
          'border-transparent shadow-none text-brand-600 underline-offset-4 hover:underline',
      },
      size: {
        default: 'h-10 px-5 py-2',
        sm:      'h-8 rounded-xl px-3 text-xs',
        lg:      'h-12 rounded-2xl px-8 text-base',
        icon:    'h-10 w-10',
      },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
)

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean
  isLoading?: boolean
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, isLoading, children, disabled, ...props }, ref) => {
    const Comp = asChild ? Slot : 'button'
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        disabled={disabled || isLoading}
        {...props}
      >
        {isLoading ? (
          <>
            <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
            Cargando…
          </>
        ) : children}
      </Comp>
    )
  },
)
Button.displayName = 'Button'

export { Button, buttonVariants }
