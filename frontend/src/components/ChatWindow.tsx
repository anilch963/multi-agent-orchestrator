import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import type { AgentState, ChatMessage } from '../types'
import { MessageBubble } from './MessageBubble'
import { AgentStatusPanel } from './AgentStatusPanel'

interface Props {
  messages: ChatMessage[]
  agentStates: AgentState[]
  isLoading: boolean
  onSend: (text: string) => void
  onStop: () => void
}

const SUGGESTIONS = [
  'Explain the CAP theorem with real-world examples',
  'Write a Python async web scraper with rate limiting',
  'Analyze the trend: [10, 14, 13, 17, 22, 19, 28]',
  'What are the latest developments in LLM research?',
]

export function ChatWindow({ messages, agentStates, isLoading, onSend, onStop }: Props) {
  const [input, setInput] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  function submit() {
    const text = input.trim()
    if (!text || isLoading) return
    setInput('')
    onSend(text)
    // Reset textarea height
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  function handleInput() {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 200) + 'px'
  }

  const isEmpty = messages.length === 0

  return (
    <div className="flex flex-col flex-1 h-full overflow-hidden">
      {/* Agent status bar */}
      {agentStates.length > 0 && <AgentStatusPanel agents={agentStates} />}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto">
        {isEmpty ? (
          <div className="flex flex-col items-center justify-center h-full gap-8 px-4">
            <div className="text-center">
              <div className="text-4xl font-bold bg-gradient-to-r from-indigo-400 to-purple-400 bg-clip-text text-transparent mb-2">
                NEXUS
              </div>
              <div className="text-nexus-muted text-sm">
                Multi-agent orchestrator — routes your queries to specialist AI agents
              </div>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
              {SUGGESTIONS.map(s => (
                <button
                  key={s}
                  onClick={() => { setInput(s); textareaRef.current?.focus() }}
                  className="text-left text-xs px-3 py-2.5 rounded-xl border border-nexus-border bg-nexus-surface hover:border-indigo-500/50 hover:bg-indigo-500/5 text-nexus-muted hover:text-nexus-text transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
            {messages.map(msg => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {/* Input area */}
      <div className="border-t border-nexus-border bg-nexus-bg px-4 py-3">
        <div className="max-w-3xl mx-auto">
          <div className="relative flex items-end gap-2 bg-nexus-surface border border-nexus-border rounded-2xl px-4 py-3 focus-within:border-indigo-500/50 transition-colors">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              onInput={handleInput}
              rows={1}
              placeholder="Ask anything — NEXUS routes to the right agent…"
              disabled={isLoading}
              className="flex-1 bg-transparent resize-none outline-none text-sm text-nexus-text placeholder-nexus-muted min-h-[24px] max-h-[200px] leading-6 disabled:opacity-60"
            />
            {isLoading ? (
              <button
                onClick={onStop}
                className="shrink-0 p-1.5 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors text-xs font-medium"
                title="Stop generation"
              >
                ■ Stop
              </button>
            ) : (
              <button
                onClick={submit}
                disabled={!input.trim()}
                className="shrink-0 p-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-500 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
                title="Send (Enter)"
              >
                <SendIcon />
              </button>
            )}
          </div>
          <p className="text-[11px] text-nexus-muted text-center mt-1.5">
            Enter to send · Shift+Enter for new line
          </p>
        </div>
      </div>
    </div>
  )
}

function SendIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
      <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
    </svg>
  )
}
