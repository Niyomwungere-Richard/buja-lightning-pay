import React, { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, SlidersHorizontal, X } from 'lucide-react'
import { api } from '@/utils/api'
import { Product, Category } from '@/types'
import { ProductCard } from '@/components/catalog/ProductCard'

export const Catalogue: React.FC = () => {
  const [products, setProducts] = useState<Product[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [params, setParams] = useSearchParams()
  const selectedCat = params.get('cat') || ''

  const fetchProducts = async () => {
    setLoading(true)
    const q = new URLSearchParams()
    if (selectedCat) q.set('category', selectedCat)
    if (search) q.set('search', search)
    const { data } = await api.get(`/products?${q}`)
    setProducts(data)
    setLoading(false)
  }

  useEffect(() => {
    api.get('/products/categories').then(r => setCategories(r.data))
  }, [])

  useEffect(() => {
    const t = setTimeout(fetchProducts, 300)
    return () => clearTimeout(t)
  }, [selectedCat, search])

  return (
    <div className="min-h-screen bg-gray-50 pb-20">
      {/* Header */}
      <div className="bg-white sticky top-14 z-10 border-b border-gray-100 px-4 py-3 space-y-3">
        {/* Search */}
        <div className="relative">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
          <input
            value={search}
            onChange={e => setSearch(e.target.value)}
            placeholder="Rechercher un produit..."
            className="w-full pl-9 pr-4 py-2.5 bg-gray-100 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-buja-green/30 focus:bg-white transition-all"
          />
          {search && (
            <button onClick={() => setSearch('')} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
              <X size={14} />
            </button>
          )}
        </div>

        {/* Filtres catégories */}
        <div className="flex gap-2 overflow-x-auto pb-1 scrollbar-hide">
          <button
            onClick={() => setParams({})}
            className={`flex-shrink-0 px-3 py-1.5 rounded-full text-xs font-semibold transition-colors ${!selectedCat ? 'bg-buja-green text-white' : 'bg-gray-100 text-gray-600'}`}
          >
            Tous
          </button>
          {categories.map(cat => (
            <button
              key={cat.id}
              onClick={() => setParams({ cat: cat.slug })}
              className={`flex-shrink-0 px-3 py-1.5 rounded-full text-xs font-semibold transition-colors whitespace-nowrap ${selectedCat === cat.slug ? 'bg-buja-green text-white' : 'bg-gray-100 text-gray-600'}`}
            >
              {cat.emoji} {cat.name}
            </button>
          ))}
        </div>
      </div>

      {/* Résultats */}
      <div className="px-4 pt-4 max-w-2xl mx-auto">
        <p className="text-xs text-gray-400 mb-3">
          {loading ? 'Chargement...' : `${products.length} produit${products.length !== 1 ? 's' : ''}`}
        </p>

        {loading ? (
          <div className="grid grid-cols-2 gap-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="bg-white rounded-2xl h-52 animate-pulse" />
            ))}
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <Search size={40} className="mx-auto mb-3 opacity-30" />
            <p className="font-medium">Aucun produit trouvé</p>
            <button onClick={() => { setSearch(''); setParams({}) }} className="text-buja-green text-sm mt-2 font-medium">
              Réinitialiser les filtres
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            {products.map((p, i) => <ProductCard key={p.id} product={p} index={i} />)}
          </div>
        )}
      </div>
    </div>
  )
}
