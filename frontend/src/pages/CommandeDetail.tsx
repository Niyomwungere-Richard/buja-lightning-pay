import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Zap, Package, MapPin, AlertTriangle } from 'lucide-react'
import { motion } from 'framer-motion'
import { api } from '@/utils/api'
import { Order, InvoiceData } from '@/types'
import { formatBIF, formatSats, formatDate, statusLabel } from '@/utils/format'
import { InvoiceQRCode } from '@/components/lightning/InvoiceQRCode'
import { ChannelStatusCard } from '@/components/lightning/ChannelStatusCard'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader } from '@/components/ui/Card'
import toast from 'react-hot-toast'

export const CommandeDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [order, setOrder] = useState<Order | null>(null)
  const [invoice, setInvoice] = useState<InvoiceData | null>(null)
  const [channelStatus, setChannelStatus] = useState<any>(null)
  const [creatingChannel, setCreatingChannel] = useState(false)
  const [loading, setLoading] = useState(true)
  const [generatingInvoice, setGeneratingInvoice] = useState(false)

  useEffect(() => {
    fetchAll()
  }, [id])

  const fetchAll = async () => {
    try {
      const [orderRes, channelRes] = await Promise.all([
        api.get(`/orders/${id}`),
        api.get('/lightning/channel-status'),
      ])
      setOrder(orderRes.data)
      setChannelStatus(channelRes.data)

      // Si invoice déjà créée, la reconstruire
      if (orderRes.data.payment_request && orderRes.data.status === 'INVOICE_CREATED') {
        setInvoice({
          order_id: orderRes.data.id,
          payment_request: orderRes.data.payment_request,
          payment_hash: orderRes.data.payment_hash!,
          amount_sats: orderRes.data.total_sats,
          amount_bif: orderRes.data.total_bif,
          expires_at: new Date(Date.now() + 3600 * 1000).toISOString(),
          qr_code_base64: '',
        })
      }
    } catch {
      navigate('/commandes')
    } finally {
      setLoading(false)
    }
  }

  const handleGenerateInvoice = async () => {
    setGeneratingInvoice(true)
    try {
      const { data } = await api.post(`/lightning/invoice/${id}`)
      setInvoice(data)
      toast.success('Invoice générée ! Scannez le QR avec Zeus.')
    } catch (e: any) {
      toast.error(e.response?.data?.detail || 'Erreur génération invoice')
    } finally {
      setGeneratingInvoice(false)
    }
  }

  const handleEnsureChannel = async () => {
    setCreatingChannel(true)
    try {
      const { data } = await api.post('/lightning/ensure-channel')
      if (data.ready) {
        setChannelStatus({ ...channelStatus, channel_active: true, local_balance_sats: data.local_balance_sats })
        toast.success('Canal prêt !')
      } else {
        toast.success(data.message)
      }
    } catch (e: any) {
      toast.error(e.response?.data?.detail || 'Erreur création canal')
    } finally {
      setCreatingChannel(false)
    }
  }

  const handlePaid = () => {
    setOrder(prev => prev ? { ...prev, status: 'PAID' } : null)
    toast.success('Paiement reçu ! 🎉', { duration: 5000 })
  }

  if (loading) return <div className="flex justify-center py-20"><div className="w-8 h-8 border-4 border-buja-green border-t-transparent rounded-full animate-spin" /></div>
  if (!order) return null

  const sl = statusLabel[order.status]

  return (
    <div className="min-h-screen bg-gray-50 pb-10">
      <div className="max-w-md mx-auto px-4 pt-4 space-y-4">
        {/* Header commande */}
        <Card>
          <div className="flex items-start justify-between mb-3">
            <div>
              <h1 className="font-heading font-bold text-lg text-gray-900">Commande #{order.id}</h1>
              <p className="text-xs text-gray-400">{formatDate(order.created_at)}</p>
            </div>
            <span className={`text-xs font-semibold px-2.5 py-1 rounded-full ${sl.color}`}>{sl.label}</span>
          </div>

          <div className="space-y-1">
            {order.items.map(item => (
              <div key={item.id} className="flex justify-between text-sm text-gray-600">
                <span>{item.product_name} × {item.quantity}</span>
                <span>{formatSats(item.unit_price_sats * item.quantity)}</span>
              </div>
            ))}
            <div className="border-t pt-2 flex justify-between font-heading font-bold">
              <span>Total</span>
              <div className="text-right">
                <span className="text-buja-green flex items-center gap-1 text-base">
                  <Zap size={14} className="fill-current" />{formatSats(order.total_sats)}
                </span>
                <p className="text-xs text-gray-400 font-normal">{formatBIF(order.total_bif)}</p>
              </div>
            </div>
          </div>

          {order.delivery_district && (
            <div className="flex items-center gap-1.5 text-xs text-gray-500 mt-2 pt-2 border-t">
              <MapPin size={12} />
              <span>{order.delivery_district}{order.delivery_address ? ` — ${order.delivery_address}` : ''}</span>
            </div>
          )}
        </Card>

        {/* Section paiement */}
        {order.status === 'PENDING' && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
            {/* Vérifier canal d'abord */}
            {channelStatus && !channelStatus.channel_active ? (
              <ChannelStatusCard
                channel={channelStatus}
                onEnsureChannel={handleEnsureChannel}
                isCreating={creatingChannel}
              />
            ) : (
              <Card>
                <CardHeader title="Payer cette commande" icon="⚡" />
                <Button
                  variant="primary"
                  fullWidth
                  size="lg"
                  loading={generatingInvoice}
                  onClick={handleGenerateInvoice}
                  icon={<Zap size={18} className="fill-white" />}
                >
                  Générer l'invoice Lightning
                </Button>
                <p className="text-xs text-center text-gray-400 mt-2">
                  Un QR Code sera affiché pour payer avec Zeus Wallet
                </p>
              </Card>
            )}
          </motion.div>
        )}

        {(order.status === 'INVOICE_CREATED' || invoice) && order.status !== 'PAID' && (
          <Card>
            <CardHeader title="Payer avec Lightning" icon="⚡" />
            {invoice ? (
              <InvoiceQRCode invoice={invoice} onPaid={handlePaid} />
            ) : (
              <Button variant="primary" fullWidth loading={generatingInvoice} onClick={handleGenerateInvoice}>
                Régénérer l'invoice
              </Button>
            )}
          </Card>
        )}

        {order.status === 'PAID' && (
          <motion.div initial={{ scale: 0.9 }} animate={{ scale: 1 }}>
            <Card className="text-center py-6">
              <div className="text-5xl mb-3">🎉</div>
              <h3 className="font-heading font-bold text-xl text-buja-green">Payée !</h3>
              <p className="text-sm text-gray-500 mt-1">
                Votre commande est en cours de préparation.
                Livraison prévue à {order.delivery_district}.
              </p>
              {order.paid_at && <p className="text-xs text-gray-400 mt-2">Payée le {formatDate(order.paid_at)}</p>}
            </Card>
          </motion.div>
        )}
      </div>
    </div>
  )
}
