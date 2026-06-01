import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Package, Zap, ChevronRight, ShoppingBag } from 'lucide-react'
import { api } from '@/utils/api'
import { Order } from '@/types'
import { formatBIF, formatSats, formatDate, statusLabel } from '@/utils/format'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'

export const Commandes: React.FC = () => {
  const [orders, setOrders] = useState<Order[]>([])
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/orders')
      .then(r => setOrders(r.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="flex justify-center py-20"><div className="w-8 h-8 border-4 border-buja-green border-t-transparent rounded-full animate-spin" /></div>

  return (
    <div className="min-h-screen bg-gray-50 pb-10">
      <div className="max-w-md mx-auto px-4 pt-4 space-y-3">
        <h1 className="font-heading font-bold text-xl text-gray-900 flex items-center gap-2">
          <Package size={20} className="text-buja-green" /> Mes commandes
        </h1>

        {orders.length === 0 ? (
          <div className="text-center py-16">
            <ShoppingBag size={44} className="text-gray-200 mx-auto mb-3" />
            <p className="font-medium text-gray-500">Aucune commande pour l'instant</p>
            <Button variant="primary" className="mt-4" onClick={() => navigate('/catalogue')} icon={<Zap size={16} className="fill-white" />}>
              Explorer le catalogue
            </Button>
          </div>
        ) : (
          orders.map(order => {
            const sl = statusLabel[order.status]
            return (
              <Link key={order.id} to={`/commande/${order.id}`}>
                <Card hover className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-buja-green-pale rounded-xl flex items-center justify-center flex-shrink-0">
                    <Zap size={18} className="text-buja-green fill-current" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <p className="font-heading font-semibold text-gray-900 text-sm">Commande #{order.id}</p>
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${sl.color}`}>{sl.label}</span>
                    </div>
                    <p className="text-xs text-gray-400 mt-0.5">{formatDate(order.created_at)}</p>
                    <p className="text-xs text-buja-green font-semibold mt-0.5">
                      {formatSats(order.total_sats)} · {formatBIF(order.total_bif)}
                    </p>
                  </div>
                  <ChevronRight size={16} className="text-gray-300 flex-shrink-0" />
                </Card>
              </Link>
            )
          })
        )}
      </div>
    </div>
  )
}
