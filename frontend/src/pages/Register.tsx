import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Zap, Mail, Lock, User } from 'lucide-react'
import { api } from '@/utils/api'
import { Button } from '@/components/ui/Button'
import toast from 'react-hot-toast'

export const Register: React.FC = () => {
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '', full_name: '' })
  const [showPwd, setShowPwd] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const { data } = await api.post('/auth/register', form)
      toast.success('Compte créé ! Vérifiez votre email.', { duration: 4000 })
      // En dev, rediriger directement vers activation
      if (data.dev_activation_token) {
        setTimeout(() => navigate(`/activate/${data.dev_activation_token}`), 1500)
      }
    } catch (e: any) {
      toast.error(e.response?.data?.detail || 'Erreur lors de l\'inscription')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center justify-center px-4 py-10">
      <div className="w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="w-14 h-14 bg-buja-green rounded-2xl flex items-center justify-center mx-auto mb-3">
            <Zap size={28} className="text-white fill-white" />
          </div>
          <h1 className="font-heading font-extrabold text-2xl text-gray-900">Créer un compte</h1>
          <p className="text-gray-500 text-sm mt-1">Obtenez votre nœud Lightning gratuit</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-white rounded-2xl p-5 shadow-sm space-y-4">
          <div className="relative">
            <User size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              value={form.full_name}
              onChange={e => setForm({ ...form, full_name: e.target.value })}
              placeholder="Nom complet (optionnel)"
              className="w-full pl-9 pr-4 py-3 bg-gray-50 rounded-xl text-sm border border-gray-200 focus:outline-none focus:ring-2 focus:ring-buja-green/30 focus:border-buja-green"
            />
          </div>
          <div className="relative">
            <Mail size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type="email"
              required
              value={form.email}
              onChange={e => setForm({ ...form, email: e.target.value })}
              placeholder="Email"
              className="w-full pl-9 pr-4 py-3 bg-gray-50 rounded-xl text-sm border border-gray-200 focus:outline-none focus:ring-2 focus:ring-buja-green/30 focus:border-buja-green"
            />
          </div>
          <div className="relative">
            <Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input
              type={showPwd ? 'text' : 'password'}
              required
              minLength={8}
              value={form.password}
              onChange={e => setForm({ ...form, password: e.target.value })}
              placeholder="Mot de passe (min. 8 caractères)"
              className="w-full pl-9 pr-10 py-3 bg-gray-50 rounded-xl text-sm border border-gray-200 focus:outline-none focus:ring-2 focus:ring-buja-green/30 focus:border-buja-green"
            />
            <button type="button" onClick={() => setShowPwd(!showPwd)} className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
              {showPwd ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>

          <Button type="submit" variant="primary" fullWidth size="lg" loading={loading} icon={<Zap size={18} className="fill-white" />}>
            Créer mon compte
          </Button>
        </form>

        <p className="text-center text-sm text-gray-500 mt-4">
          Déjà un compte ?{' '}
          <Link to="/login" className="text-buja-green font-semibold">Se connecter</Link>
        </p>

        <div className="bg-buja-green-pale rounded-xl p-3 mt-4 text-xs text-buja-green">
          <p className="font-semibold mb-1">⚡ Ce qui se passe après l'inscription :</p>
          <ul className="space-y-0.5 text-green-700">
            <li>✓ Activation par email (lien automatique en mode dev)</li>
            <li>✓ Création automatique de votre nœud Lightning</li>
            <li>✓ Canal ouvert avec le nœud marchand</li>
            <li>✓ Prêt à payer en ~60 secondes !</li>
          </ul>
        </div>
      </div>
    </div>
  )
}
