import React, { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { ShoppingCart, Zap, MapPin, ArrowLeft, Plus, Minus } from 'lucide-react'
import { motion } from 'framer-motion'
import { api } from '@/utils/api'
import { Product } from '@/types'
import { formatBIF, formatSats } from '@/utils/format'
import { useCartStore } from '@/store/cartStore'
import { Button } from '@/components/ui/Button'
import toast from 'react-hot-toast'

export const ProductDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [product, setProduct] = useState<Product | null>(null)
  const [qty, setQty] = useState(1)
  const { addItem } = useCartStore()

  useEffect(() => {
    api.get(`/products/${id}`).then(r => setProduct(r.data)).catch(() => navigate('/catalogue'))
  }, [id])

  if (!product) return <div className="flex justify-center py-20"><div className="w-8 h-8 border-4 border-buja-green border-t-transparent rounded-full animate-spin" /></div>

  const handleAdd = () => {
    addItem(product, qty)
    toast.success(`${qty}× ${product.name} ajouté !`, { icon: '🛍️', style: { background: '#E8F5E9', color: '#1B5E20' } })
  }

  return (
    <div className="min-h-screen bg-white pb-28">
      {/* Image */}
      <div className="relative">
        <button onClick={() => navigate(-1)} className="absolute top-4 left-4 z-10 w-9 h-9 bg-white/90 backdrop-blur-sm rounded-full flex items-center justify-center shadow">
          <ArrowLeft size={18} />
        </button>
        <img src={product.image_url || 'https://via.placeholder.com/400x250'} alt={product.name} className="w-full h-60 object-cover" />
      </div>

      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="px-4 pt-5 max-w-md mx-auto space-y-4">
        {product.category && (
          <span className="text-xs bg-buja-green-pale text-buja-green px-3 py-1 rounded-full font-medium">
            {product.category.emoji} {product.category.name}
          </span>
        )}

        <h1 className="font-heading font-extrabold text-2xl text-gray-900">{product.name}</h1>

        {product.origin_location && (
          <p className="flex items-center gap-1.5 text-sm text-gray-400">
            <MapPin size={14} /> Origine : {product.origin_location}
          </p>
        )}

        {product.description && (
          <p className="text-sm text-gray-600 leading-relaxed">{product.description}</p>
        )}

        {/* Prix */}
        <div className="bg-buja-green-pale rounded-2xl p-4 flex items-center justify-between">
          <div>
            <p className="font-heading font-bold text-2xl text-buja-green flex items-center gap-1">
              <Zap size={20} className="fill-current" />{formatSats(product.price_sats)}
            </p>
            <p className="text-sm text-gray-500">{formatBIF(product.price_bif)}</p>
          </div>
          <div className="text-right">
            <p className="text-xs text-gray-400">Stock</p>
            <p className="font-semibold text-gray-700">{product.stock} disponibles</p>
          </div>
        </div>

        {/* Quantité */}
        <div className="flex items-center gap-4">
          <span className="text-sm font-medium text-gray-700">Quantité</span>
          <div className="flex items-center gap-3 bg-gray-100 rounded-xl px-4 py-2">
            <button onClick={() => setQty(Math.max(1, qty - 1))} className="text-gray-600 font-bold text-lg w-6 text-center">−</button>
            <span className="font-heading font-bold text-lg w-6 text-center">{qty}</span>
            <button onClick={() => setQty(Math.min(product.stock, qty + 1))} className="text-buja-green font-bold text-lg w-6 text-center">+</button>
          </div>
          <span className="text-sm text-buja-green font-semibold ml-auto">{formatSats(product.price_sats * qty)}</span>
        </div>
      </motion.div>

      {/* Bouton fixe */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t p-4 max-w-md mx-auto">
        <Button
          variant="primary"
          fullWidth
          size="lg"
          disabled={!product.is_available || product.stock === 0}
          onClick={handleAdd}
          icon={<ShoppingCart size={18} />}
        >
          {product.is_available ? `Ajouter au panier · ${formatSats(product.price_sats * qty)}` : 'Indisponible'}
        </Button>
      </div>
    </div>
  )
}
