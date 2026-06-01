export const formatBIF = (amount: number): string =>
  new Intl.NumberFormat('fr-BI', { style: 'currency', currency: 'BIF', maximumFractionDigits: 0 }).format(amount)

export const formatSats = (sats: number): string => {
  if (sats >= 1_000_000) return `${(sats / 1_000_000).toFixed(2)}M sats`
  if (sats >= 1_000) return `${(sats / 1_000).toFixed(1)}k sats`
  return `${sats} sats`
}

export const formatDate = (iso: string): string =>
  new Intl.DateTimeFormat('fr-BI', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }).format(new Date(iso))

export const truncate = (str: string, n: number): string =>
  str.length > n ? `${str.slice(0, n)}...` : str

export const statusLabel: Record<string, { label: string; color: string }> = {
  PENDING:         { label: 'En attente',    color: 'text-yellow-600 bg-yellow-50' },
  INVOICE_CREATED: { label: 'À payer',       color: 'text-blue-600 bg-blue-50' },
  PAID:            { label: 'Payée ✅',      color: 'text-green-700 bg-green-50' },
  PREPARING:       { label: 'En préparation',color: 'text-orange-600 bg-orange-50' },
  DELIVERED:       { label: 'Livrée',        color: 'text-gray-600 bg-gray-100' },
  CANCELLED:       { label: 'Annulée',       color: 'text-red-600 bg-red-50' },
}

export const nodeStatusLabel: Record<string, { label: string; color: string; icon: string }> = {
  NOT_CREATED:     { label: 'Non créé',      color: 'text-gray-500',   icon: '○' },
  CREATING:        { label: 'Création...',   color: 'text-blue-500',   icon: '⟳' },
  FUNDING:         { label: 'Financement..', color: 'text-yellow-500', icon: '💰' },
  OPENING_CHANNEL: { label: 'Canal...',      color: 'text-orange-500', icon: '⚡' },
  READY:           { label: 'Prêt',          color: 'text-green-600',  icon: '✅' },
  ERROR:           { label: 'Erreur',        color: 'text-red-600',    icon: '✗' },
}

export const BUJUMBURA_DISTRICTS = [
  'Rohero', 'Ngagara', 'Bwiza', 'Mukaza', 'Kigobe',
  'Nyakabiga', 'Buyenzi', 'Cibitoke', 'Kamenge', 'Musaga',
  'Kinindo', 'Kinama', 'Mutakura', 'Buterere', 'Gihosha',
]
