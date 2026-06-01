import React from 'react'
import { motion } from 'framer-motion'
import { Check, Loader2, Box, Wallet, Zap, CheckCircle2, AlertCircle } from 'lucide-react'
import { NodeStatus } from '@/types'
import { clsx } from 'clsx'

const STEPS: Array<{ key: NodeStatus; label: string; sublabel: string; icon: React.ReactNode }> = [
  { key: 'CREATING',        label: 'Création du nœud',    sublabel: 'Démarrage du conteneur LND',      icon: <Box size={18} /> },
  { key: 'FUNDING',         label: 'Financement',         sublabel: 'Envoi de fonds on-chain (regtest)',icon: <Wallet size={18} /> },
  { key: 'OPENING_CHANNEL', label: 'Canal Lightning',     sublabel: 'Ouverture du canal avec le marchand', icon: <Zap size={18} /> },
  { key: 'READY',           label: 'Prêt !',              sublabel: 'Nœud actif — vous pouvez payer',  icon: <CheckCircle2 size={18} /> },
]

const ORDER: NodeStatus[] = ['CREATING', 'FUNDING', 'OPENING_CHANNEL', 'READY']

interface Props {
  currentStatus: NodeStatus
  progress: number
  message: string
  errorMessage?: string
}

export const NodeProvisionStepper: React.FC<Props> = ({ currentStatus, progress, message, errorMessage }) => {
  const currentIdx = ORDER.indexOf(currentStatus)
  const isError = currentStatus === 'ERROR'

  return (
    <div className="space-y-5">
      {/* Progress bar */}
      <div className="bg-gray-100 rounded-full h-2 overflow-hidden">
        <motion.div
          className="h-full bg-buja-green rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${isError ? 0 : progress}%` }}
          transition={{ duration: 0.5, ease: 'easeOut' }}
        />
      </div>

      {/* Message courant */}
      <div className="flex items-center gap-2 text-sm">
        {isError ? (
          <AlertCircle size={16} className="text-buja-red flex-shrink-0" />
        ) : currentStatus !== 'READY' ? (
          <Loader2 size={16} className="text-buja-green animate-spin flex-shrink-0" />
        ) : (
          <CheckCircle2 size={16} className="text-buja-green flex-shrink-0" />
        )}
        <span className={isError ? 'text-buja-red font-medium' : 'text-gray-600'}>
          {isError ? errorMessage || 'Erreur lors du provisioning' : message}
        </span>
      </div>

      {/* Étapes */}
      <div className="space-y-3">
        {STEPS.map((step, idx) => {
          const done    = !isError && currentIdx > idx
          const active  = !isError && currentIdx === idx
          const pending = isError || currentIdx < idx

          return (
            <motion.div
              key={step.key}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.1 }}
              className={clsx(
                'flex items-center gap-3 p-3 rounded-xl transition-all',
                done   && 'bg-green-50',
                active && 'bg-buja-green-pale ring-1 ring-buja-green',
                pending && 'bg-gray-50 opacity-50'
              )}
            >
              {/* Icône statut */}
              <div className={clsx(
                'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0',
                done   && 'bg-buja-green text-white',
                active && 'bg-buja-green text-white',
                pending && 'bg-gray-200 text-gray-400'
              )}>
                {done ? <Check size={16} /> : active ? <Loader2 size={16} className="animate-spin" /> : step.icon}
              </div>

              {/* Labels */}
              <div className="flex-1">
                <p className={clsx('text-sm font-semibold', done || active ? 'text-gray-800' : 'text-gray-400')}>
                  {step.label}
                </p>
                <p className={clsx('text-xs', done || active ? 'text-gray-500' : 'text-gray-300')}>
                  {step.sublabel}
                </p>
              </div>

              {done && <Check size={14} className="text-buja-green" />}
            </motion.div>
          )
        })}
      </div>
    </div>
  )
}
