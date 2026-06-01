import React from 'react'
import { Zap, ArrowDown, ArrowUp, AlertTriangle, RefreshCw } from 'lucide-react'
import { ChannelStatus } from '@/types'
import { formatSats, formatBIF } from '@/utils/format'
import { Card, CardHeader } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'

interface Props {
  channel: ChannelStatus | null
  onEnsureChannel: () => void
  isCreating?: boolean
}

export const ChannelStatusCard: React.FC<Props> = ({ channel, onEnsureChannel, isCreating }) => {
  if (!channel) return null

  const pct = channel.capacity_sats > 0
    ? Math.round((channel.local_balance_sats / channel.capacity_sats) * 100)
    : 0

  return (
    <Card>
      <CardHeader
        title="Canal Lightning"
        subtitle={channel.status_message}
        icon="⚡"
        action={
          <span className={`text-xs font-semibold px-2 py-0.5 rounded-full ${channel.channel_active ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-600'}`}>
            {channel.channel_active ? 'Actif' : 'Inactif'}
          </span>
        }
      />

      {channel.channel_active ? (
        <div className="space-y-3">
          {/* Barre de capacité */}
          <div>
            <div className="flex justify-between text-xs text-gray-500 mb-1">
              <span>Peut envoyer</span>
              <span>Capacité totale</span>
            </div>
            <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-buja-green to-buja-green-light rounded-full transition-all duration-500"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          {/* Balances */}
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-green-50 rounded-xl p-3 text-center">
              <div className="flex items-center justify-center gap-1 text-buja-green mb-1">
                <ArrowUp size={14} />
                <span className="text-xs font-semibold">Peut envoyer</span>
              </div>
              <p className="font-heading font-bold text-buja-green">{formatSats(channel.local_balance_sats)}</p>
              <p className="text-xs text-gray-400">{formatBIF(channel.local_balance_sats * 950)}</p>
            </div>
            <div className="bg-blue-50 rounded-xl p-3 text-center">
              <div className="flex items-center justify-center gap-1 text-blue-600 mb-1">
                <ArrowDown size={14} />
                <span className="text-xs font-semibold">Peut recevoir</span>
              </div>
              <p className="font-heading font-bold text-blue-600">{formatSats(channel.remote_balance_sats)}</p>
              <p className="text-xs text-gray-400">{formatBIF(channel.remote_balance_sats * 950)}</p>
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-3">
          <div className="bg-yellow-50 rounded-xl p-3 flex gap-2">
            <AlertTriangle size={16} className="text-yellow-600 flex-shrink-0 mt-0.5" />
            <p className="text-sm text-yellow-700">
              Aucun canal actif. Créez un canal pour pouvoir payer.
            </p>
          </div>
          <Button
            variant="primary"
            fullWidth
            loading={isCreating}
            icon={<Zap size={16} className="fill-white" />}
            onClick={onEnsureChannel}
          >
            {isCreating ? 'Création en cours...' : 'Créer un canal automatiquement'}
          </Button>
        </div>
      )}
    </Card>
  )
}
