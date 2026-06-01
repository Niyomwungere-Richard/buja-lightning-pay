import React from 'react'
import { clsx } from 'clsx'

interface BadgeProps {
  children: React.ReactNode
  className?: string
  variant?: 'green' | 'red' | 'gold' | 'gray' | 'blue'
}

export const Badge: React.FC<BadgeProps> = ({ children, className, variant = 'gray' }) => {
  const variants = {
    green: 'bg-green-100 text-green-800',
    red:   'bg-red-100 text-red-800',
    gold:  'bg-yellow-100 text-yellow-800',
    gray:  'bg-gray-100 text-gray-700',
    blue:  'bg-blue-100 text-blue-800',
  }
  return (
    <span className={clsx('inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium', variants[variant], className)}>
      {children}
    </span>
  )
}
