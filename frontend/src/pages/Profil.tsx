import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { QRCodeSVG } from 'qrcode.react'
import { Zap, LogOut, ExternalLink, RefreshCw, Smartphone } from 'lucide-react'
import { useAuthStore } from '@/store/authStore'
import { api } from '@/utils/api'
import { NodeInfo, ChannelStatus, ZeusConnect } from '@/types'
import { formatSats, formatBIF, formatDate, nodeStatusLabel } from '@/utils/format'
import { Card, CardHeader } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { NodeProvisionStepper } from '@/components/lightning/NodeProvisionStepper'
import { useLightningStore } from '@/store/lightningStore'
import { useNodeProvision } from '@/hooks/useNodeProvision'

export const Profil: React.FC = () => {
  const { user, logout, refreshMe } = useAuthStore()
  const navigate = useNavigate()
  const [nodeInfo, setNodeInfo] = useState<NodeInfo | null>(null)
  const [channel, setChannel] = useState<ChannelStatus | null>(null)
  const [zeusConnect, setZeusConnect] = useState<ZeusConnect | null>(null)
  const [showZeus, setShowZeus] = useState(false)
  const { nodeStatus, provisionProgress, provisionMessage } = useLightningStore()

  const isProvisioning = ['CREATING', 'FUNDING', 'OPENING_CHANNEL'].includes(user?.node_status || '')

  useNodeProvision(isProvisioning)

  useEffect(() => {
    if (!user) { navigate('/login'); return }
    fetchNodeInfo()
  }, [user])

  const fetchNodeInfo = async () => {
    try {
      const [nodeRes, channelRes] = await Promise.all([
        api.get('/lightning/node-status'),
        api.get('/lightning/channel-status'),
      ])
      setNodeInfo(nodeRes.data)
      setChannel(channelRes.data)
    } catch {}
  }

  const fetchZeusConnect = async () => {
    try {
      const { data } = await api.get('/lightning/zeus-connect-qr')
      setZeusConnect(data)
      setShowZeus(true)
    } catch (e: any) {
      alert(e.response?.data?.detail || 'Nœud non prêt')
    }
  }

  if (!user) return null

  const ns = nodeStatusLabel[user.node_status || 'NOT_CREATED']

  return (
    <div className="min-h-screen bg-gray-50 pb-10">
      <div className="max-w-md mx-auto px-4 pt-4 space-y-4">
        {/* Profil */}
        <Card>
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-buja-green rounded-2xl flex items-center justify-center text-white font-heading font-bold text-lg">
              {(user.full_name || user.email)[0].toUpperCase()}
            </div>
            <div className="flex-1">
              <p className="font-heading font-bold text-gray-900">{user.full_name || user.email}</p>
              <p className="text-xs text-gray-400">{user.email}</p>
              <span className="text-xs bg-buja-green-pale text-buja-green px-2 py-0.5 rounded-full font-medium">
                {user.role === 'ADMIN' ? '👑 Admin' : '👤 Client'}
              </span>
            </div>
            <button onClick={() => { logout(); navigate('/') }} className="p-2 text-gray-400 hover:text-buja-red rounded-lg">
              <LogOut size={18} />
            </button>
          </div>
        </Card>

        {/* Statut nœud */}
        <Card>
          <CardHeader
            title="Mon nœud Lightning"
            icon="⚡"
            action={
              <span className={`text-xs font-semibold ${ns.color}`}>
                {ns.icon} {ns.label}
              </span>
            }
          />

          {isProvisioning && (
            <NodeProvisionStepper
              currentStatus={nodeStatus || user.node_status as any || 'CREATING'}
              progress={provisionProgress}
              message={provisionMessage || 'Initialisation...'}
            />
          )}

          {user.node_status === 'READY' && nodeInfo && (
            <div className="space-y-3">
              <div className="bg-gray-50 rounded-xl p-3 space-y-1.5">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Alias</span>
                  <span className="font-medium text-gray-800">{nodeInfo.alias}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Pubkey</span>
                  <span className="font-mono text-xs text-gray-600">
                    {nodeInfo.pubkey ? `${nodeInfo.pubkey.slice(0, 12)}...` : '—'}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Port gRPC</span>
                  <span className="font-medium">{nodeInfo.grpc_port}</span>
                </div>
              </div>

              {channel && (
                <div className="grid grid-cols-2 gap-2">
                  <div className="bg-green-50 rounded-xl p-3 text-center">
                    <p className="text-xs text-gray-500 mb-1">Peut envoyer</p>
                    <p className="font-heading font-bold text-buja-green text-sm">{formatSats(channel.local_balance_sats)}</p>
                  </div>
                  <div className="bg-blue-50 rounded-xl p-3 text-center">
                    <p className="text-xs text-gray-500 mb-1">Peut recevoir</p>
                    <p className="font-heading font-bold text-blue-600 text-sm">{formatSats(channel.remote_balance_sats)}</p>
                  </div>
                </div>
              )}

              <Button
                variant="secondary"
                fullWidth
                icon={<Smartphone size={16} />}
                onClick={fetchZeusConnect}
              >
                Connecter Zeus Wallet
              </Button>
            </div>
          )}

          {user.node_status === 'ERROR' && nodeInfo?.error_message && (
            <div className="bg-red-50 rounded-xl p-3 text-sm text-buja-red">
              ❌ {nodeInfo.error_message}
            </div>
          )}

          {!user.node_status && (
            <p className="text-sm text-gray-500 text-center py-2">
              Activez votre compte pour créer votre nœud Lightning
            </p>
          )}
        </Card>

        {/* Zeus Connect Modal */}
        {showZeus && zeusConnect && (
          <Card>
            <CardHeader
              title="Connecter Zeus Wallet"
              icon="📱"
              action={<button onClick={() => setShowZeus(false)} className="text-gray-400 text-sm">Fermer</button>}
            />
            <div className="flex flex-col items-center space-y-4">
              <div className="bg-white p-3 rounded-2xl border-2 border-gray-100">
                <QRCodeSVG value={zeusConnect.connection_string} size={200} fgColor="#1B5E20" />
              </div>
              <div className="space-y-2 w-full">
                {zeusConnect.instructions.map((step, i) => (
                  <p key={i} className="text-xs text-gray-600 flex gap-2">
                    <span className="text-buja-green font-bold flex-shrink-0">{i + 1}.</span>
                    {step.replace(`${i + 1}. `, '')}
                  </p>
                ))}
              </div>
              <a href="https://zeusln.app" target="_blank" rel="noreferrer" className="text-sm text-buja-green flex items-center gap-1 font-semibold">
                Télécharger Zeus Wallet <ExternalLink size={14} />
              </a>
            </div>
          </Card>
        )}

        <button onClick={fetchNodeInfo} className="w-full flex items-center justify-center gap-1.5 text-sm text-gray-400 hover:text-buja-green py-2">
          <RefreshCw size={14} />
          Actualiser
        </button>
      </div>
    </div>
  )
}
