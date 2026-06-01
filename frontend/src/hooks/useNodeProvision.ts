import { useEffect, useRef } from 'react'
import { WS_BASE } from '@/utils/api'
import { useLightningStore } from '@/store/lightningStore'
import { useAuthStore } from '@/store/authStore'
import { WsMessage, NodeStatus } from '@/types'

export function useNodeProvision(enabled = true) {
  const wsRef = useRef<WebSocket | null>(null)
  const { setProvision, setNodeStatus } = useLightningStore()
  const { token, refreshMe } = useAuthStore()

  useEffect(() => {
    if (!enabled || !token) return

    const connect = () => {
      const ws = new WebSocket(`${WS_BASE}/lightning/ws/node-provision?token=${token}`)
      wsRef.current = ws

      ws.onmessage = (e) => {
        const msg: WsMessage = JSON.parse(e.data)
        if (msg.type === 'node_provision') {
          setProvision(msg.progress, msg.message, msg.phase as NodeStatus)
          if (msg.phase === 'READY') {
            refreshMe()
          }
        }
      }

      ws.onerror = () => ws.close()
      ws.onclose = () => {
        // Reconnexion automatique si non READY
        const { nodeStatus } = useLightningStore.getState()
        if (nodeStatus !== 'READY' && nodeStatus !== 'ERROR') {
          setTimeout(connect, 3000)
        }
      }
    }

    connect()
    return () => wsRef.current?.close()
  }, [enabled, token])
}

export function usePaymentWatch(paymentHash: string | undefined, onPaid: (data: any) => void) {
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!paymentHash) return

    const ws = new WebSocket(`${WS_BASE}/lightning/ws/payment/${paymentHash}`)
    wsRef.current = ws

    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      if (msg.type === 'payment_confirmed') onPaid(msg)
    }

    return () => ws.close()
  }, [paymentHash])
}
