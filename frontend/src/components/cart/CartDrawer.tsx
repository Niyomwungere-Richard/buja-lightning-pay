import React from 'react'
import { useNavigate } from 'react-router-dom'
import { X, ShoppingCart, Trash2, Plus, Minus, Zap } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { useCartStore } from '@/store/cartStore'
import { useAuthStore } from '@/store/authStore'
import { formatBIF, formatSats } from '@/utils/format'
import { Button } from '@/components/ui/Button'

export const CartDrawer: React.FC = () => {
  const { items, isOpen, toggleCart, removeItem, updateQty, clearCart, totalSats, totalBIF } = useCartStore()
  const { user } = useAuthStore()
  const navigate = useNavigate()

  const handleCheckout = () => {
    toggleCart()
    if (!user) {
      navigate('/register')
    } else if (!user.is_active) {
      navigate('/profil')
    } else {
      navigate('/panier')
    }
  }

  return (
    <>
      {/* Overlay */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/40 z-40"
            onClick={toggleCart}
          />
        )}
      </AnimatePresence>

      {/* Drawer */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ x: '100%' }} animate={{ x: 0 }} exit={{ x: '100%' }}
            transition={{ type: 'spring', damping: 25, stiffness: 300 }}
            className="fixed right-0 top-0 h-full w-full max-w-sm bg-white shadow-xl z-50 flex flex-col"
          >
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b">
              <div className="flex items-center gap-2">
                <ShoppingCart size={20} className="text-buja-green" />
                <h2 className="font-heading font-bold text-gray-900">Mon Panier</h2>
                {items.length > 0 && (
                  <span className="bg-buja-green text-white text-xs rounded-full px-2 py-0.5">{items.length}</span>
                )}
              </div>
              <button onClick={toggleCart} className="p-1.5 hover:bg-gray-100 rounded-lg">
                <X size={18} />
              </button>
            </div>

            {/* Items */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {items.length === 0 ? (
                <div className="text-center py-12 text-gray-400">
                  <ShoppingCart size={40} className="mx-auto mb-3 opacity-30" />
                  <p className="font-medium">Panier vide</p>
                  <p className="text-sm mt-1">Ajoutez des produits pour commencer</p>
                </div>
              ) : (
                items.map(({ product, quantity }) => (
                  <div key={product.id} className="flex gap-3 bg-gray-50 rounded-xl p-3">
                    <img
                      src={product.image_url || 'https://via.placeholder.com/60'}
                      alt={product.name}
                      className="w-14 h-14 rounded-lg object-cover flex-shrink-0"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm text-gray-900 truncate">{product.name}</p>
                      <p className="text-xs text-buja-green font-semibold">{formatSats(product.price_sats)}</p>
                      <p className="text-xs text-gray-400">{formatBIF(product.price_bif)}</p>
                      <div className="flex items-center gap-2 mt-1.5">
                        <button onClick={() => updateQty(product.id, quantity - 1)} className="w-6 h-6 rounded-full bg-gray-200 flex items-center justify-center hover:bg-gray-300">
                          <Minus size={12} />
                        </button>
                        <span className="text-sm font-semibold w-4 text-center">{quantity}</span>
                        <button onClick={() => updateQty(product.id, quantity + 1)} className="w-6 h-6 rounded-full bg-buja-green-pale text-buja-green flex items-center justify-center hover:bg-green-200">
                          <Plus size={12} />
                        </button>
                        <button onClick={() => removeItem(product.id)} className="ml-auto text-gray-400 hover:text-buja-red">
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {/* Footer */}
            {items.length > 0 && (
              <div className="p-4 border-t bg-gray-50 space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-gray-600 font-medium">Total</span>
                  <div className="text-right">
                    <p className="font-heading font-bold text-buja-green text-lg flex items-center gap-1">
                      <Zap size={16} className="fill-current" />
                      {formatSats(totalSats())}
                    </p>
                    <p className="text-xs text-gray-500">{formatBIF(totalBIF())}</p>
                  </div>
                </div>
                <Button variant="primary" fullWidth size="lg" onClick={handleCheckout} icon={<Zap size={18} className="fill-white" />}>
                  {user ? 'Commander' : 'Se connecter pour commander'}
                </Button>
                <button onClick={clearCart} className="w-full text-xs text-gray-400 hover:text-buja-red text-center py-1">
                  Vider le panier
                </button>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </>
  )
}
