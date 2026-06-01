import React from 'react'
import { Link } from 'react-router-dom'
import { ShoppingCart, Zap, MapPin } from 'lucide-react'
import { motion } from 'framer-motion'
import { Product } from '@/types'
import { formatBIF, formatSats } from '@/utils/format'
import { useCartStore } from '@/store/cartStore'
import toast from 'react-hot-toast'

interface Props {
  product: Product
  index?: number
}

export const ProductCard: React.FC<Props> = ({ product, index = 0 }) => {
  const { addItem } = useCartStore()

  const handleAdd = (e: React.MouseEvent) => {
    e.preventDefault()
    addItem(product)
    toast.success(`${product.name} ajouté !`, {
      icon: '🛍️',
      style: { background: '#E8F5E9', color: '#1B5E20', fontWeight: '600' },
      duration: 2000,
    })
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05 }}
      className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden group hover:shadow-md hover:-translate-y-0.5 transition-all duration-200"
    >
      <Link to={`/produit/${product.id}`}>
        <div className="relative overflow-hidden">
          <img
            src={product.image_url || 'https://via.placeholder.com/300x200?text=Produit'}
            alt={product.name}
            className="w-full h-40 object-cover group-hover:scale-105 transition-transform duration-300"
          />
          {product.stock <= 5 && product.stock > 0 && (
            <span className="absolute top-2 right-2 bg-buja-red text-white text-xs px-2 py-0.5 rounded-full font-semibold">
              Plus que {product.stock} !
            </span>
          )}
          {!product.is_available && (
            <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
              <span className="text-white font-semibold text-sm">Indisponible</span>
            </div>
          )}
          {product.category && (
            <span className="absolute top-2 left-2 bg-white/90 backdrop-blur-sm text-xs px-2 py-0.5 rounded-full font-medium text-gray-700">
              {product.category.emoji} {product.category.name}
            </span>
          )}
        </div>

        <div className="p-3">
          <h3 className="font-heading font-semibold text-gray-900 text-sm leading-tight mb-0.5 line-clamp-2">
            {product.name}
          </h3>

          {product.origin_location && (
            <p className="text-xs text-gray-400 flex items-center gap-1 mb-2">
              <MapPin size={10} />
              {product.origin_location}
            </p>
          )}

          <div className="flex items-end justify-between">
            <div>
              <p className="font-heading font-bold text-buja-green flex items-center gap-0.5 text-sm">
                <Zap size={12} className="fill-current" />
                {formatSats(product.price_sats)}
              </p>
              <p className="text-xs text-gray-400">{formatBIF(product.price_bif)}</p>
            </div>

            <button
              onClick={handleAdd}
              disabled={!product.is_available || product.stock === 0}
              className="w-8 h-8 bg-buja-green text-white rounded-xl flex items-center justify-center hover:bg-buja-green-light transition-colors disabled:opacity-40 disabled:cursor-not-allowed active:scale-95"
            >
              <ShoppingCart size={14} />
            </button>
          </div>
        </div>
      </Link>
    </motion.div>
  )
}
