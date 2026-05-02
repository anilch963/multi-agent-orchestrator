import { useState, useCallback, useRef } from 'react'
import { streamChat, getConversation } from '../api/client'
import type { ChatMessage, AgentState, AgentName, Conversation } from '../types'

const AGENT_LABELS: Record<string, string> = {
  router: 'Router',
  search_agent: 'Search Agent',
  code_agent: 'Code Agent',
  data_agent: 'Data Agent',
  synthesizer: 'Synthesizer',
}

function makeId() {
  return Math.random().toString(36).slice(2, 10)
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [agentStates, setAgentStates] = useState<AgentState[]>([])
  const [isLoading, setIsLoading] = useState(false)
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null)
  const abortRef = useRef<(() => void) | null>(null)

  const loadConversation = useCallback(async (conv: Conversation) => {
    const data = await getConversation(conv.id)
    setCurrentConversationId(conv.id)
    setAgentStates([])
    setMessages(
      data.messages.map((m: {
        id: string; role: string; content: string;
        agents_used?: AgentName[]; agent_outputs?: Record<string, unknown>; created_at: string
      }) => ({
        id: m.id,
        role: m.role,
        content: m.content,
        agentsUsed: m.agents_used ?? [],
        agentOutputs: m.agent_outputs ?? {},
        createdAt: new Date(m.created_at),
      }))
    )
  }, [])

  const newChat = useCallback(() => {
    setMessages([])
    setAgentStates([])
    setCurrentConversationId(null)
  }, [])

  const sendMessage = useCallback((text: string) => {
    if (!text.trim() || isLoading) return

    // Append user message immediately
    const userMsg: ChatMessage = {
      id: makeId(),
      role: 'user',
      content: text,
      agentsUsed: [],
      agentOutputs: {},
      createdAt: new Date(),
    }

    // Placeholder assistant message
    const assistantId = makeId()
    const assistantMsg: ChatMessage = {
      id: assistantId,
      role: 'assistant',
      content: '',
      agentsUsed: [],
      agentOutputs: {},
      isStreaming: true,
      createdAt: new Date(),
    }

    setMessages(prev => [...prev, userMsg, assistantMsg])
    setAgentStates([])
    setIsLoading(true)

    let streamingContent = ''

    const abort = streamChat(
      text,
      currentConversationId,
      (event) => {
        const type = event.type as string

        if (type === 'init') {
          const cid = event.conversation_id as string
          setCurrentConversationId(cid)
        }

        else if (type === 'node_start') {
          const node = event.node as string
          const label = (event.label as string) ?? AGENT_LABELS[node] ?? node
          setAgentStates(prev => {
            const exists = prev.find(a => a.name === node as AgentName)
            if (exists) return prev.map(a => a.name === node ? { ...a, status: 'running' } : a)
            return [...prev, {
              name: node as AgentName,
              label,
              status: 'running',
              toolsUsed: [],
              durationMs: 0,
            }]
          })
        }

        else if (type === 'node_end') {
          const node = event.node as string
          const data = (event.data ?? {}) as Record<string, unknown>
          setAgentStates(prev =>
            prev.map(a => a.name === node
              ? {
                  ...a,
                  status: 'done',
                  toolsUsed: (data.tools_used as string[]) ?? a.toolsUsed,
                  durationMs: (data.duration_ms as number) ?? a.durationMs,
                }
              : a
            )
          )
        }

        else if (type === 'text_chunk') {
          streamingContent += event.content as string
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantId ? { ...m, content: streamingContent } : m
            )
          )
        }

        else if (type === 'done') {
          const agentsUsed = (event.agents_used as AgentName[]) ?? []
          const agentOutputs = (event.agent_outputs as Record<string, { tools_used: string[]; duration_ms: number }>) ?? {}
          setMessages(prev =>
            prev.map(m =>
              m.id === assistantId
                ? { ...m, isStreaming: false, agentsUsed, agentOutputs }
                : m
            )
          )
          setIsLoading(false)
          // Mark all agents done
          setAgentStates(prev => prev.map(a => ({ ...a, status: 'done' })))
        }
      },
      () => {
        setIsLoading(false)
        setMessages(prev =>
          prev.map(m => m.id === assistantId ? { ...m, isStreaming: false } : m)
        )
      },
      (err) => {
        setIsLoading(false)
        setMessages(prev =>
          prev.map(m =>
            m.id === assistantId
              ? { ...m, isStreaming: false, content: `Error: ${err}` }
              : m
          )
        )
      }
    )

    abortRef.current = abort
  }, [isLoading, currentConversationId])

  const stopGeneration = useCallback(() => {
    abortRef.current?.()
    setIsLoading(false)
    setMessages(prev => prev.map(m => m.isStreaming ? { ...m, isStreaming: false } : m))
  }, [])

  return {
    messages,
    agentStates,
    isLoading,
    currentConversationId,
    sendMessage,
    stopGeneration,
    loadConversation,
    newChat,
  }
}
