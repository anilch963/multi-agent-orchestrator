export type AgentName = 'search' | 'code' | 'data' | 'router' | 'synthesizer'

export type AgentStatus = 'idle' | 'running' | 'done' | 'error'

export interface AgentState {
  name: AgentName
  label: string
  status: AgentStatus
  toolsUsed: string[]
  durationMs: number
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  agentsUsed: AgentName[]
  agentOutputs: Record<string, { tools_used: string[]; duration_ms: number }>
  isStreaming?: boolean
  createdAt: Date
}

export interface Conversation {
  id: string
  title: string | null
  createdAt: string
  updatedAt: string
  messageCount: number
}

// SSE event types
export type SSEEvent =
  | { type: 'init'; conversation_id: string }
  | { type: 'node_start'; node: string; label: string }
  | { type: 'node_end'; node: string; data: Record<string, unknown> }
  | { type: 'text_chunk'; content: string }
  | { type: 'synthesis_done'; final_response: string; agents_used: AgentName[]; agent_outputs: Record<string, unknown> }
  | { type: 'done'; conversation_id: string; message_id?: string; agents_used?: AgentName[]; agent_outputs?: Record<string, unknown> }
  | { type: 'error'; message: string }
