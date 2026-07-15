import type { Config } from 'tailwindcss'
import tailwindAnimate from 'tailwindcss-animate'

export default {
  darkMode: ['class'],
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Lora"', 'serif'],
        sans: ['"Inter"', 'sans-serif'],
      },
      colors: {
        brand: {
          50:  '#eef2ff',
          100: '#e0e7ff',
          200: '#c7d2fe',
          400: '#818cf8',
          500: '#6366f1',
          600: '#4f46e5',
          700: '#4338ca',
          900: '#312e81',
        },
        risk: {
          low:    '#059669',
          medium: '#d97706',
          high:   '#dc2626',
        },
        clay: {
          bg:     '#ededf7',
          purple: '#e8e5fa',
          blue:   '#e2eefa',
          green:  '#e2f5ed',
          amber:  '#fdf3e2',
          red:    '#fce8e8',
          pink:   '#fce8f4',
        },
        border:      'hsl(var(--border))',
        input:       'hsl(var(--input))',
        ring:        'hsl(var(--ring))',
        background:  'hsl(var(--background))',
        foreground:  'hsl(var(--foreground))',
        primary: {
          DEFAULT:    'hsl(var(--primary))',
          foreground: 'hsl(var(--primary-foreground))',
        },
        secondary: {
          DEFAULT:    'hsl(var(--secondary))',
          foreground: 'hsl(var(--secondary-foreground))',
        },
        destructive: {
          DEFAULT:    'hsl(var(--destructive))',
          foreground: 'hsl(var(--destructive-foreground))',
        },
        muted: {
          DEFAULT:    'hsl(var(--muted))',
          foreground: 'hsl(var(--muted-foreground))',
        },
        accent: {
          DEFAULT:    'hsl(var(--accent))',
          foreground: 'hsl(var(--accent-foreground))',
        },
        card: {
          DEFAULT:    'hsl(var(--card))',
          foreground: 'hsl(var(--card-foreground))',
        },
      },
      borderRadius: {
        xl:   '1rem',
        '2xl': '1.25rem',
        '3xl': '1.5rem',
        '4xl': '2rem',
        lg:   'var(--radius)',
        md:   'calc(var(--radius) - 2px)',
        sm:   'calc(var(--radius) - 4px)',
      },
      boxShadow: {
        clay:    '6px 6px 0px 0px rgba(99,91,199,0.20), inset 0 1px 0 rgba(255,255,255,0.9)',
        'clay-sm': '4px 4px 0px 0px rgba(99,91,199,0.18), inset 0 1px 0 rgba(255,255,255,0.9)',
        'clay-lg': '8px 8px 0px 0px rgba(99,91,199,0.22), inset 0 1px 0 rgba(255,255,255,0.9)',
        'clay-xl': '10px 10px 0px 0px rgba(99,91,199,0.24), inset 0 1px 0 rgba(255,255,255,0.9)',
        'clay-red':   '6px 6px 0px 0px rgba(220,38,38,0.22)',
        'clay-amber': '6px 6px 0px 0px rgba(217,119,6,0.22)',
        'clay-green': '6px 6px 0px 0px rgba(16,185,129,0.22)',
        'clay-brand': '6px 6px 0px 0px rgba(67,56,202,0.35)',
      },
      keyframes: {
        'accordion-down': { from: { height: '0' }, to: { height: 'var(--radix-accordion-content-height)' } },
        'accordion-up':   { from: { height: 'var(--radix-accordion-content-height)' }, to: { height: '0' } },
        'fade-in': {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to:   { opacity: '1', transform: 'translateY(0)' },
        },
        'clay-in': {
          from: { opacity: '0', transform: 'translateY(12px) scale(0.97)' },
          to:   { opacity: '1', transform: 'translateY(0) scale(1)' },
        },
      },
      animation: {
        'accordion-down': 'accordion-down 0.2s ease-out',
        'accordion-up':   'accordion-up 0.2s ease-out',
        'fade-in':        'fade-in 0.3s ease-out',
        'clay-in':        'clay-in 0.35s cubic-bezier(.22,1,.36,1) both',
      },
    },
  },
  plugins: [tailwindAnimate],
} satisfies Config
