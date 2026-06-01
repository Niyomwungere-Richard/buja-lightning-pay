import React, { useEffect, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { CheckCircle2, AlertCircle, Zap } from 'lucide-react'
import { motion } from 'framer-motion'
import { api } from '@/utils/api'
import { useAuthStore } from '@/store/authStore'
import { useLightningStore } from '@/store/lightningStore'
import { useNodeProvision } from '@/hooks/useNodeProvision'
import { NodeProvisionStepper } from '@/components/lightning/NodeProvisionStepper'
import { Button } from '@/components/ui/Button'

export const Activate: React.FC = () => {
  const { token } = useParams<{ token: string }>()
  const navigate = useNavigate()
  const { login, token: authToken } = useAuthStore()
  const { nodeStatus, provisionProgress, provisionMessage } = useLightningStore()

  const [phase, setPhase] = useState<'activating' | 'provisioning' | 'done' | 'error'>('activating')
  const [activationData, setActivationData] = useState<any>(null)
  const [errorMsg, setErrorMsg] = useState('')

  // Activer le compte
  useEffect(() => {
    if (!token) { setPhase('error'); setErrorMsg('Token manquant'); return }
    api.get(`/auth/activate/${token}`)
      .then(r => {
        setActivationData(r.data)
        setPhase('provisioning')
      })
      .catch(e => {
        setPhase('error')
        setErrorMsg(e.response?.data?.detail || 'Token invalide ou expiré')
      })
  }, [token])

  // Écoute WebSocket de progression (activé quand authToken dispo)
  useNodeProvision(phase === 'provisioning' && !!authToken)

  // Détecter READY
  useEffect(() => {
    if (nodeStatus === 'READY') setPhase('done')
    if (nodeStatus === 'ERROR') setPhase('error')
  }, [nodeStatus])

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm space-y-6">
        {/* Logo */}
        <div className="text-center">
          <div className="w-14 h-14 bg-buja-green rounded-2xl flex items-center justify-center mx-auto mb-3">
            <Zap size={28} className="text-white fill-white" />
          </div>
          <h1 className="font-heading font-extrabold text-2xl text-gray-900">Activation du compte</h1>
        </div>

        {/* Contenu selon la phase */}
        {phase === 'activating' && (
          <div className="bg-white rounded-2xl p-6 shadow-sm text-center">
            <div className="w-10 h-10 border-4 border-buja-green border-t-transparent rounded-full animate-spin mx-auto mb-3" />
            <p className="text-gray-600 font-medium">Activation en cours...</p>
          </div>
        )}

        {phase === 'provisioning' && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-white rounded-2xl p-5 shadow-sm">
            <div className="mb-4 text-center">
              <p className="font-heading font-bold text-gray-800">✅ Compte activé !</p>
              <p className="text-sm text-gray-500 mt-1">Votre nœud Lightning est en cours de création...</p>
            </div>
            <NodeProvisionStepper
              currentStatus={nodeStatus}
              progress={provisionProgress}
              message={provisionMessage || 'Initialisation...'}
            />
            <p className="text-xs text-gray-400 text-center mt-4">
              Cette opération prend environ 30–60 secondes
            </p>
          </motion.div>
        )}

        {phase === 'done' && (
          <motion.div initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="bg-white rounded-2xl p-6 shadow-sm text-center space-y-4">
            <motion.div initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: 'spring', delay: 0.1 }}>
              <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto">
                <CheckCircle2 size={40} className="text-buja-green" />
              </div>
            </motion.div>
            <div>
              <h2 className="font-heading font-bold text-xl text-gray-900">Tout est prêt ! 🎉</h2>
              <p className="text-sm text-gray-500 mt-2">
                Votre nœud Lightning est actif. Vous pouvez maintenant acheter et payer avec Bitcoin Lightning.
              </p>
            </div>
            <div className="space-y-2">
              <Button variant="primary" fullWidth size="lg" onClick={() => navigate('/catalogue')} icon={<Zap size={18} className="fill-white" />}>
                Explorer le catalogue
              </Button>
              <Button variant="ghost" fullWidth onClick={() => navigate('/profil')}>
                Voir mon profil & nœud
              </Button>
            </div>
          </motion.div>
        )}

        {phase === 'error' && (
          <div className="bg-white rounded-2xl p-6 shadow-sm text-center space-y-4">
            <AlertCircle size={40} className="text-buja-red mx-auto" />
            <div>
              <h2 className="font-heading font-bold text-xl text-gray-900">Erreur d'activation</h2>
              <p className="text-sm text-gray-500 mt-1">{errorMsg}</p>
            </div>
            <Link to="/register">
              <Button variant="secondary" fullWidth>Retour à l'inscription</Button>
            </Link>
          </div>
        )}
      </div>
    </div>
  )
}
