import React, { useState, useEffect, useCallback } from 'react'
import { QRCodeSVG } from 'qrcode.react'
import { Copy, Check, ExternalLink, Zap, Clock, CheckCircle2, AlertCircle } from 'lucide-react'
import { motion, AnimatePresence } from 'framer-motion'
import { InvoiceData } from '@/types'
import { formatSats, formatBIF } from '@/utils/format'
import { usePaymentWatch } from '@/hooks/useNodeProvision'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'

interface InvoiceQRCodeProps {
  invoice: InvoiceData
  onPaid?: (data: any) => void
}

export const InvoiceQRCode: React.FC<InvoiceQRCodeProps> = ({ invoice, onPaid }) => {
  const [copied, setCopied] = useState(false)
  const [paid, setPaid] = useState(false)
  const [timeLeft, setTimeLeft] = useState(0)

  // Calculer le temps restant
  useEffect(() => {
    const calc = () => {
      const remaining = Math.max(0, Math.floor((new Date(invoice.expires_at).getTime() - Date.now()) / 1000))
      setTimeLeft(remaining)
    }
    calc()
    const interval = setInterval(calc, 1000)
    return () => clearInterval(interval)
  }, [invoice.expires_at])

  // WebSocket pour détecter le paiement
  usePaymentWatch(invoice.payment_hash, (data) => {
    setPaid(true)
    onPaid?.(data)
  })

  const handleCopy = useCallback(() => {
    navigator.clipboard.writeText(invoice.payment_request)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }, [invoice.payment_request])

  const handleZeusOpen = useCallback(() => {
    // Deep link Zeus Wallet
    const zeusUrl = `zeusln://payment?invoice=${invoice.payment_request}`
    window.location.href = zeusUrl
    // Fallback après 500ms
    setTimeout(() => {
      // Si Zeus n'est pas installé, on ne fait rien
    }, 500)
  }, [invoice.payment_request])

  const formatTime = (s: number) => {
    const m = Math.floor(s / 60)
    const sec = s % 60
    return `${m}:${sec.toString().padStart(2, '0')}`
  }

  if (paid) {
    return (
      <motion.div
        initial={{ scale: 0.8, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        className="text-center py-10"
      >
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', delay: 0.1 }}
          className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4"
        >
          <CheckCircle2 size={48} className="text-buja-green" />
        </motion.div>
        <h3 className="font-heading font-bold text-2xl text-buja-green mb-2">Paiement reçu ! ✅</h3>
        <p className="text-gray-500">{formatSats(invoice.amount_sats)} confirmés</p>
        <p className="text-sm text-gray-400 mt-1">{formatBIF(invoice.amount_bif)}</p>
      </motion.div>
    )
  }

  if (timeLeft === 0) {
    return (
      <div className="text-center py-8">
        <AlertCircle size={40} className="text-buja-red mx-auto mb-3" />
        <p className="font-heading font-semibold text-gray-700">Invoice expirée</p>
        <p className="text-sm text-gray-500 mt-1">Veuillez régénérer une nouvelle invoice</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Montant */}
      <div className="text-center bg-buja-green-pale rounded-xl p-3">
        <p className="text-sm text-gray-500 font-medium">Montant à payer</p>
        <p className="font-heading font-bold text-2xl text-buja-green flex items-center justify-center gap-1 mt-1">
          <Zap size={22} className="fill-current" />
          {formatSats(invoice.amount_sats)}
        </p>
        <p className="text-sm text-gray-500">{formatBIF(invoice.amount_bif)}</p>
      </div>

      {/* QR Code */}
      <div className="flex flex-col items-center">
        <div className="bg-white p-3 rounded-2xl shadow-inner border-2 border-gray-100">
          <QRCodeSVG
            value={invoice.payment_request.toUpperCase()}
            size={220}
            fgColor="#1B5E20"
            bgColor="#FFFFFF"
            level="L"
            includeMargin={false}
          />
        </div>

        {/* Timer */}
        <div className={`flex items-center gap-1.5 mt-3 text-sm font-medium ${timeLeft < 60 ? 'text-buja-red' : 'text-gray-500'}`}>
          <Clock size={14} />
          <span>Expire dans {formatTime(timeLeft)}</span>
        </div>
      </div>

      {/* Actions */}
      <div className="space-y-2.5">
        {/* Bouton Zeus - Principal */}
        <Button
          variant="primary"
          fullWidth
          size="lg"
          icon={<Zap size={18} className="fill-white" />}
          onClick={handleZeusOpen}
        >
          Ouvrir dans Zeus Wallet
        </Button>

        {/* Copier invoice */}
        <Button
          variant="secondary"
          fullWidth
          icon={copied ? <Check size={16} /> : <Copy size={16} />}
          onClick={handleCopy}
          className={copied ? 'border-green-400 text-green-600' : ''}
        >
          {copied ? 'Copié !' : 'Copier l\'invoice BOLT11'}
        </Button>
      </div>

      {/* Instructions */}
      <div className="bg-buja-gold-pale rounded-xl p-3 text-xs text-gray-600">
        <p className="font-semibold text-gray-700 mb-1">Comment payer ?</p>
        <ol className="space-y-1 list-decimal list-inside">
          <li>Ouvrez <strong>Zeus Wallet</strong> sur votre téléphone</li>
          <li>Appuyez sur <strong>"Ouvrir dans Zeus"</strong> ci-dessus</li>
          <li>Ou copiez l'invoice et collez-la dans Zeus</li>
          <li>Confirmez le paiement dans Zeus</li>
        </ol>
        <p className="mt-2 text-gray-400">
          Pas de Zeus ? <a href="https://zeusln.app" target="_blank" rel="noreferrer" className="text-buja-green underline">Télécharger Zeus ↗</a>
        </p>
      </div>

      {/* Payment request tronqué */}
      <div className="bg-gray-50 rounded-lg p-2">
        <p className="text-xs text-gray-400 font-mono break-all leading-relaxed">
          {invoice.payment_request.slice(0, 60)}...
        </p>
      </div>
    </div>
  )
}
