import React from 'react'
import { clsx } from 'clsx'
import { Loader2 } from 'lucide-react'

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'gold'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  fullWidth?: boolean
  icon?: React.ReactNode
}

export const Button: React.FC<ButtonProps> = ({
  children, variant = 'primary', size = 'md',
  loading, fullWidth, icon, className, disabled, ...props
}) => {
  const base = 'inline-flex items-center justify-center gap-2 font-heading font-semibold rounded-xl transition-all duration-200 focus:outline-none focus:ring-2 focus:ring-offset-2 active:scale-95'
  const variants = {
    primary:   'bg-buja-green text-white hover:bg-buja-green-light focus:ring-buja-green shadow-md hover:shadow-lg',
    secondary: 'bg-white text-buja-green border-2 border-buja-green hover:bg-buja-green-pale focus:ring-buja-green',
    ghost:     'bg-transparent text-buja-gray hover:bg-gray-100 focus:ring-gray-300',
    danger:    'bg-buja-red text-white hover:bg-buja-red-light focus:ring-buja-red shadow-md',
    gold:      'bg-buja-gold text-buja-dark hover:bg-buja-gold-light focus:ring-buja-gold shadow-md',
  }
  const sizes = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-5 py-2.5 text-base',
    lg: 'px-7 py-3.5 text-lg',
  }
  return (
    <button
      {...props}
      disabled={disabled || loading}
      className={clsx(base, variants[variant], sizes[size], fullWidth && 'w-full', (disabled || loading) && 'opacity-60 cursor-not-allowed', className)}
    >
      {loading ? <Loader2 className="animate-spin" size={16} /> : icon}
      {children}
    </button>
  )
}
