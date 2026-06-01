import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Trash2, Zap, MapPin, ChevronDown, ShoppingBag } from 'lucide-react'
import { useCartStore } from '@/store/cartStore'
import { useAuthStore } from '@/store/authStore'
import { formatBIF, formatSats, BUJUMBURA_DISTRICTS } from '@/utils/format'
import { api } from '@/utils/api'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import toast from 'react-hot-toast'

export const Panier: React.FC = () => {
  const navigate = useNavigate()
  const { items, removeItem, updateQty, clearCart, totalSats, totalBIF } = useCartStore()
  const { user } = useAuthStore()
  const [district, setDistrict] = useState('')
  const [address, setAddress] = useState('')
  const [loading, setLoading] = useState(false)

  const handleOrder = async () => {
    if (!district) { toast.error('Sélectionnez votre quartier de livraison'); return }
    if (!user) { navigate('/register'); return }
    setLoading(true)
    try {
      const payload = {
        items: items.map(i => ({ product_id: i.product.id, quantity: i.quantity })),
        delivery_district: district,
        delivery_address: address,
      }
      const { data } = await api.post('/orders', payload)
      clearCart()
      navigate(`/commande/${data.id}`)
    } catch (e: any) {
      toast.error(e.response?.data?.detail || 'Erreur lors de la commande')
    } finally {
      setLoading(false)
    }
  }

  if (items.length === 0) {
    return (
      <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center px-4">
        <ShoppingBag size={48} className="text-gray-300 mb-4" />
        <h2 className="font-heading font-bold text-xl text-gray-700 mb-2">Panier vide</h2>
        <p className="text-gray-400 text-sm mb-6">Ajoutez des produits depuis le catalogue</p>
        <Button variant="primary" onClick={() => navigate('/catalogue')} icon={<ShoppingBag size={16} />}>
          Voir le catalogue
        </Button>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 pb-32">
      <div className="max-w-md mx-auto px-4 pt-4 space-y-4">
        <h1 className="font-heading font-bold text-xl text-gray-900">Mon panier</h1>

        {/* Articles */}
        <Card>
          <div className="divide-y divide-gray-50 -mx-1">
            {items.map(({ product, quantity }) => (
              <div key={product.id} className="flex gap-3 py-3 px-1">
                <img src={product.image_url || ''} alt={product.name} className="w-14 h-14 rounded-xl object-cover flex-shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm text-gray-900 truncate">{product.name}</p>
                  <p className="text-xs text-buja-green font-semibold">{formatSats(product.price_sats)}</p>
                  <div className="flex items-center gap-3 mt-1.5">
                    <div className="flex items-center gap-2 bg-gray-100 rounded-lg px-2 py-1">
                      <button onClick={() => updateQty(product.id, quantity - 1)} className="text-gray-500 hover:text-gray-700 font-bold text-sm w-4">−</button>
                      <span className="text-sm font-semibold">{quantity}</span>
                      <button onClick={() => updateQty(product.id, quantity + 1)} className="text-gray-500 hover:text-gray-700 font-bold text-sm w-4">+</button>
                    </div>
                    <span className="text-xs font-semibold text-buja-green ml-auto">{formatSats(product.price_sats * quantity)}</span>
                    <button onClick={() => removeItem(product.id)} className="text-gray-300 hover:text-buja-red">
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </Card>

        {/* Livraison */}
        <Card>
          <h3 className="font-heading font-semibold text-gray-800 mb-3 flex items-center gap-2">
            <MapPin size={16} className="text-buja-green" /> Livraison à Bujumbura
          </h3>
          <div className="space-y-3">
            <div className="relative">
              <select
                value={district}
                onChange={e => setDistrict(e.target.value)}
                className="w-full appearance-none bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-buja-green/30"
              >
                <option value="">Sélectionner votre quartier *</option>
                {BUJUMBURA_DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
              <ChevronDown size={16} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 pointer-events-none" />
            </div>
            <input
              value={address}
              onChange={e => setAddress(e.target.value)}
              placeholder="Adresse précise (optionnel)"
              className="w-full bg-gray-50 border border-gray-200 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-buja-green/30"
            />
          </div>
        </Card>

        {/* Récapitulatif */}
        <Card>
          <div className="space-y-2">
            {items.map(i => (
              <div key={i.product.id} className="flex justify-between text-sm text-gray-600">
                <span>{i.product.name} × {i.quantity}</span>
                <span className="font-medium">{formatSats(i.product.price_sats * i.quantity)}</span>
              </div>
            ))}
            <div className="border-t pt-2 flex justify-between font-heading font-bold text-gray-900">
              <span>Total</span>
              <div className="text-right">
                <p className="text-buja-green flex items-center gap-1"><Zap size={14} className="fill-current" />{formatSats(totalSats())}</p>
                <p className="text-xs text-gray-400 font-normal">{formatBIF(totalBIF())}</p>
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Bouton fixe en bas */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t p-4 max-w-md mx-auto">
        <Button
          variant="primary"
          fullWidth
          size="lg"
          loading={loading}
          onClick={handleOrder}
          icon={<Zap size={18} className="fill-white" />}
        >
          Commander — {formatSats(totalSats())}
        </Button>
      </div>
    </div>
  )
}
