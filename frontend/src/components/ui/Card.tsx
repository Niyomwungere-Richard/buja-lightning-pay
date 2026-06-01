import React from 'react'
import { clsx } from 'clsx'

interface CardProps {
  children: React.ReactNode
  className?: string
  padding?: boolean
  hover?: boolean
  onClick?: () => void
}

export const Card: React.FC<CardProps> = ({ children, className, padding = true, hover, onClick }) => (
  <div
    onClick={onClick}
    className={clsx(
      'bg-white rounded-2xl shadow-sm border border-gray-100',
      padding && 'p-4',
      hover && 'hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 cursor-pointer',
      className
    )}
  >
    {children}
  </div>
)

export const CardHeader: React.FC<{ title: string; subtitle?: string; icon?: React.ReactNode; action?: React.ReactNode }> = ({ title, subtitle, icon, action }) => (
  <div className="flex items-start justify-between mb-4">
    <div className="flex items-center gap-2">
      {icon && <span className="text-2xl">{icon}</span>}
      <div>
        <h3 className="font-heading font-semibold text-gray-900 text-base">{title}</h3>
        {subtitle && <p className="text-sm text-gray-500">{subtitle}</p>}
      </div>
    </div>
    {action}
  </div>
)
