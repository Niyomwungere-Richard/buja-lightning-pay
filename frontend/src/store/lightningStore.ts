import { create } from 'zustand'
import { NodeStatus, ChannelStatus, NodeBalance } from '@/types'

interface LightningState {
  nodeStatus: NodeStatus
  provisionProgress: number
  provisionMessage: string
  channelStatus: ChannelStatus | null
  balance: NodeBalance | null
  setNodeStatus: (s: NodeStatus) => void
  setProvision: (progress: number, message: string, phase: NodeStatus) => void
  setChannelStatus: (s: ChannelStatus) => void
  setBalance: (b: NodeBalance) => void
}

export const useLightningStore = create<LightningState>((set) => ({
  nodeStatus: 'NOT_CREATED',
  provisionProgress: 0,
  provisionMessage: '',
  channelStatus: null,
  balance: null,
  setNodeStatus: (nodeStatus) => set({ nodeStatus }),
  setProvision: (provisionProgress, provisionMessage, nodeStatus) =>
    set({ provisionProgress, provisionMessage, nodeStatus }),
  setChannelStatus: (channelStatus) => set({ channelStatus }),
  setBalance: (balance) => set({ balance }),
}))
