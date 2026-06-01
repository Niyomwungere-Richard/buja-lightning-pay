import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Zap, ArrowRight, MapPin, ShoppingBag } from 'lucide-react'
import { motion } from 'framer-motion'
import { api } from '@/utils/api'
import { Product, Category } from '@/types'
import { ProductCard } from '@/components/catalog/ProductCard'
import { Button } from '@/components/ui/Button'

export const Home: React.FC = () => {
  const [featured, setFeatured] = useState<Product[]>([])
  const [categories, setCategories] = useState<Category[]>([])

  useEffect(() => {
    api.get('/products?available_only=true').then(r => setFeatured(r.data.slice(0, 6)))
    api.get('/products/categories').then(r => setCategories(r.data))
  }, [])

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Hero */}
      <section className="bg-gradient-to-br from-buja-green via-buja-green-light to-green-600 text-white px-4 pt-10 pb-14 relative overflow-hidden">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute top-4 right-4 text-8xl">🌿</div>
          <div className="absolute bottom-4 left-4 text-6xl">☕</div>
        </div>
        <div className="max-w-md mx-auto relative">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 bg-white/20 rounded-lg flex items-center justify-center">
                <Zap size={18} className="fill-white text-white" />
              </div>
              <span className="text-white/80 text-sm font-medium">Bitcoin Lightning Network</span>
            </div>
            <h1 className="font-heading font-extrabold text-3xl leading-tight mb-3">
              Le marché de<br />
              <span className="text-buja-gold">Bujumbura</span><br />
              en ligne ⚡
            </h1>
            <p className="text-white/75 text-sm leading-relaxed mb-6">
              Achetez des produits locaux burundais et payez en satoshis via Lightning Network. Café, artisanat, fruits et bien plus.
            </p>
            <div className="flex gap-3">
              <Link to="/catalogue">
                <Button variant="gold" size="lg" icon={<ShoppingBag size={18} />}>
                  Voir le catalogue
                </Button>
              </Link>
            </div>
            <div className="flex items-center gap-1.5 mt-4 text-white/60 text-xs">
              <MapPin size={12} />
              <span>Livraison dans tous les quartiers de Bujumbura</span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Catégories */}
      <section className="px-4 py-6 max-w-2xl mx-auto">
        <h2 className="font-heading font-bold text-gray-800 text-lg mb-3">Catégories</h2>
        <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide">
          <Link to="/catalogue" className="flex-shrink-0 bg-buja-green text-white px-4 py-2 rounded-full text-sm font-semibold">
            Tout
          </Link>
          {categories.map(cat => (
            <Link
              key={cat.id}
              to={`/catalogue?cat=${cat.slug}`}
              className="flex-shrink-0 bg-white border border-gray-200 text-gray-700 px-4 py-2 rounded-full text-sm font-medium hover:border-buja-green hover:text-buja-green transition-colors whitespace-nowrap"
            >
              {cat.emoji} {cat.name}
            </Link>
          ))}
        </div>
      </section>

      {/* Produits en vedette */}
      <section className="px-4 pb-8 max-w-2xl mx-auto">
        <div className="flex items-center justify-between mb-3">
          <h2 className="font-heading font-bold text-gray-800 text-lg">Produits populaires</h2>
          <Link to="/catalogue" className="text-sm text-buja-green font-semibold flex items-center gap-1">
            Voir tout <ArrowRight size={14} />
          </Link>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {featured.map((p, i) => <ProductCard key={p.id} product={p} index={i} />)}
        </div>
      </section>

      {/* CTA Lightning */}
      <section className="px-4 pb-10 max-w-2xl mx-auto">
        <div className="bg-gradient-to-r from-buja-dark to-gray-800 rounded-2xl p-5 text-white">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 bg-buja-gold/20 rounded-xl flex items-center justify-center flex-shrink-0">
              <Zap size={20} className="text-buja-gold fill-current" />
            </div>
            <div>
              <h3 className="font-heading font-bold text-base mb-1">Paiements instantanés ⚡</h3>
              <p className="text-white/60 text-xs leading-relaxed">
                Inscrivez-vous pour obtenir votre nœud Lightning personnel et payer en satoshis en quelques secondes.
              </p>
              <Link to="/register">
                <button className="mt-3 text-buja-gold text-sm font-semibold flex items-center gap-1 hover:gap-2 transition-all">
                  Commencer <ArrowRight size={14} />
                </button>
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
