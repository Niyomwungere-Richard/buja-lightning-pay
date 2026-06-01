import React, { useEffect, useState } from 'react'
import { Users, Package, Zap, TrendingUp, RefreshCw, Server } from 'lucide-react'
import { api } from '@/utils/api'
import { formatSats, formatBIF, formatDate, statusLabel, nodeStatusLabel } from '@/utils/format'
import { Card, CardHeader } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import toast from 'react-hot-toast'

export const Admin: React.FC = () => {
  const [stats, setStats] = useState<any>(null)
  const [orders, setOrders] = useState<any[]>([])
  const [nodes, setNodes] = useState<any[]>([])
  const [tab, setTab] = useState<'stats' | 'orders' | 'nodes'>('stats')

  useEffect(() => { fetchAll() }, [])

  const fetchAll = async () => {
    const [s, o, n] = await Promise.all([
      api.get('/admin/stats'),
      api.get('/admin/orders'),
      api.get('/admin/nodes'),
    ])
    setStats(s.data); setOrders(o.data); setNodes(n.data)
  }

  const handleFaucet = async (userId: number) => {
    try {
      await api.post(`/admin/faucet/${userId}`)
      toast.success('Faucet envoyé !')
    } catch { toast.error('Erreur faucet') }
  }

  const handleMine = async () => {
    try {
      await api.post('/admin/mine/6')
      toast.success('6 blocs minés')
    } catch { toast.error('Erreur minage') }
  }

  return (
    <div className="min-h-screen bg-gray-50 pb-10">
      <div className="max-w-2xl mx-auto px-4 pt-4 space-y-4">
        <div className="flex items-center justify-between">
          <h1 className="font-heading font-bold text-xl text-gray-900">👑 Dashboard Admin</h1>
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" onClick={handleMine} icon={<Zap size={14} />}>Miner</Button>
            <Button variant="ghost" size="sm" onClick={fetchAll} icon={<RefreshCw size={14} />}>Refresh</Button>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 bg-white rounded-xl p-1 border border-gray-100">
          {(['stats', 'orders', 'nodes'] as const).map(t => (
            <button key={t} onClick={() => setTab(t)}
              className={`flex-1 py-2 text-sm font-semibold rounded-lg transition-colors capitalize ${tab === t ? 'bg-buja-green text-white' : 'text-gray-500 hover:text-gray-700'}`}>
              {t === 'stats' ? '📊 Stats' : t === 'orders' ? '📦 Commandes' : '⚡ Nœuds'}
            </button>
          ))}
        </div>

        {/* Stats */}
        {tab === 'stats' && stats && (
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: 'Utilisateurs', value: stats.total_users, sub: `${stats.active_users} actifs`, icon: <Users size={18} /> },
              { label: 'Commandes', value: stats.total_orders, sub: `${stats.paid_orders} payées`, icon: <Package size={18} /> },
              { label: 'Revenus', value: formatSats(stats.total_revenue_sats), sub: formatBIF(stats.total_revenue_bif), icon: <Zap size={18} className="fill-current" /> },
              { label: 'Nœuds actifs', value: nodes.filter(n => n.status === 'READY').length, sub: `/ ${nodes.length} total`, icon: <Server size={18} /> },
            ].map(({ label, value, sub, icon }) => (
              <Card key={label} className="text-center">
                <div className="w-9 h-9 bg-buja-green-pale rounded-xl flex items-center justify-center text-buja-green mx-auto mb-2">{icon}</div>
                <p className="font-heading font-bold text-xl text-gray-900">{value}</p>
                <p className="text-xs text-gray-500">{label}</p>
                <p className="text-xs text-gray-400">{sub}</p>
              </Card>
            ))}
          </div>
        )}

        {/* Commandes */}
        {tab === 'orders' && (
          <div className="space-y-2">
            {orders.map(o => {
              const sl = statusLabel[o.status]
              return (
                <Card key={o.id} padding>
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-sm text-gray-900">Commande #{o.id}</p>
                      <p className="text-xs text-gray-400">{formatDate(o.created_at)}</p>
                    </div>
                    <div className="text-right">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${sl.color}`}>{sl.label}</span>
                      <p className="text-xs text-buja-green font-semibold mt-1">{formatSats(o.total_sats)}</p>
                    </div>
                  </div>
                </Card>
              )
            })}
          </div>
        )}

        {/* Nœuds */}
        {tab === 'nodes' && (
          <div className="space-y-2">
            {nodes.map(n => {
              const ns = nodeStatusLabel[n.status] || nodeStatusLabel['ERROR']
              return (
                <Card key={n.id} padding>
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="font-semibold text-sm text-gray-900">{n.alias || `user-${n.user_id}`}</p>
                      <p className="text-xs text-gray-400">{n.user_email}</p>
                      <p className="text-xs text-gray-400 font-mono">{n.host}:{n.grpc_port}</p>
                    </div>
                    <div className="text-right space-y-1">
                      <p className={`text-xs font-semibold ${ns.color}`}>{ns.icon} {ns.label}</p>
                      <p className="text-xs text-buja-green">{formatSats(n.local_balance_sats)}</p>
                      {n.status === 'READY' && (
                        <button onClick={() => handleFaucet(n.user_id)} className="text-xs text-buja-green underline">
                          Faucet
                        </button>
                      )}
                    </div>
                  </div>
                </Card>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
