import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import { Navbar } from '@/components/layout/Navbar'
import { CartDrawer } from '@/components/cart/CartDrawer'
import { Home } from '@/pages/Home'
import { Catalogue } from '@/pages/Catalogue'
import { ProductDetail } from '@/pages/ProductDetail'
import { Panier } from '@/pages/Panier'
import { Register } from '@/pages/Register'
import { Login } from '@/pages/Login'
import { Activate } from '@/pages/Activate'
import { Profil } from '@/pages/Profil'
import { Commandes } from '@/pages/Commandes'
import { CommandeDetail } from '@/pages/CommandeDetail'
import { Admin } from '@/pages/Admin'
import { useAuthStore } from '@/store/authStore'

const PrivateRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, token } = useAuthStore()
  if (!token) return <Navigate to="/login" replace />
  return <>{children}</>
}

const AdminRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user } = useAuthStore()
  if (!user || user.role !== 'ADMIN') return <Navigate to="/" replace />
  return <>{children}</>
}

export const App: React.FC = () => {
  const { token, refreshMe } = useAuthStore()

  useEffect(() => {
    if (token) refreshMe()
  }, [])

  return (
    <BrowserRouter>
      <Toaster
        position="top-center"
        toastOptions={{
          style: { fontFamily: "'Noto Sans', sans-serif", fontSize: '14px', borderRadius: '12px' },
        }}
      />
      <Navbar />
      <CartDrawer />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/catalogue" element={<Catalogue />} />
        <Route path="/produit/:id" element={<ProductDetail />} />
        <Route path="/panier" element={<Panier />} />
        <Route path="/register" element={<Register />} />
        <Route path="/login" element={<Login />} />
        <Route path="/activate/:token" element={<Activate />} />
        <Route path="/profil" element={<PrivateRoute><Profil /></PrivateRoute>} />
        <Route path="/commandes" element={<PrivateRoute><Commandes /></PrivateRoute>} />
        <Route path="/commande/:id" element={<PrivateRoute><CommandeDetail /></PrivateRoute>} />
        <Route path="/admin" element={<PrivateRoute><AdminRoute><Admin /></AdminRoute></PrivateRoute>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
