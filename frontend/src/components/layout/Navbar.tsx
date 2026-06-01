import React from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { ShoppingCart, User, Zap, LogOut, LayoutDashboard, Package } from 'lucide-react'
import { useCartStore } from '@/store/cartStore'
import { useAuthStore } from '@/store/authStore'
import { clsx } from 'clsx'

export const Navbar: React.FC = () => {
  const { totalItems, toggleCart } = useCartStore()
  const { user, logout } = useAuthStore()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const count = totalItems()

  return (
    <nav className="sticky top-0 z-50 bg-white border-b border-gray-100 shadow-sm">
      <div className="max-w-6xl mx-auto px-4">
        <div className="flex items-center justify-between h-14">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-1.5">
            <div className="w-7 h-7 bg-buja-green rounded-lg flex items-center justify-center">
              <Zap size={16} className="text-white fill-white" />
            </div>
            <span className="font-heading font-bold text-buja-green text-base leading-none">
              Buja<span className="text-buja-gold">⚡</span>Pay
            </span>
          </Link>

          {/* Nav links desktop */}
          <div className="hidden md:flex items-center gap-1">
            {[
              { to: '/', label: 'Accueil' },
              { to: '/catalogue', label: 'Catalogue' },
            ].map(({ to, label }) => (
              <Link
                key={to}
                to={to}
                className={clsx(
                  'px-3 py-1.5 rounded-lg text-sm font-medium transition-colors',
                  pathname === to ? 'bg-buja-green-pale text-buja-green' : 'text-gray-600 hover:text-buja-green hover:bg-gray-50'
                )}
              >
                {label}
              </Link>
            ))}
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2">
            {/* Panier */}
            <button
              onClick={toggleCart}
              className="relative p-2 text-gray-600 hover:text-buja-green hover:bg-gray-50 rounded-lg transition-colors"
            >
              <ShoppingCart size={20} />
              {count > 0 && (
                <span className="absolute -top-0.5 -right-0.5 w-4 h-4 bg-buja-red text-white text-xs rounded-full flex items-center justify-center font-bold">
                  {count}
                </span>
              )}
            </button>

            {user ? (
              <div className="flex items-center gap-1">
                {user.role === 'ADMIN' && (
                  <Link to="/admin" className="p-2 text-gray-600 hover:text-buja-green hover:bg-gray-50 rounded-lg transition-colors">
                    <LayoutDashboard size={18} />
                  </Link>
                )}
                <Link to="/commandes" className="p-2 text-gray-600 hover:text-buja-green hover:bg-gray-50 rounded-lg transition-colors">
                  <Package size={18} />
                </Link>
                <Link to="/profil" className="p-2 text-gray-600 hover:text-buja-green hover:bg-gray-50 rounded-lg transition-colors">
                  <User size={18} />
                </Link>
                <button
                  onClick={() => { logout(); navigate('/') }}
                  className="p-2 text-gray-400 hover:text-buja-red hover:bg-red-50 rounded-lg transition-colors"
                >
                  <LogOut size={18} />
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link to="/login" className="text-sm font-medium text-gray-600 hover:text-buja-green px-2 py-1">
                  Connexion
                </Link>
                <Link
                  to="/register"
                  className="bg-buja-green text-white text-sm font-semibold px-3 py-1.5 rounded-lg hover:bg-buja-green-light transition-colors"
                >
                  S'inscrire
                </Link>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}
