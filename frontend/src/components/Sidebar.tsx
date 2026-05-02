import { useEffect, useState, useCallback } from 'react'
import { listConversations, deleteConversation } from '../api/client'
import type { Conversation } from '../types'

interface Props {
  currentId: string | null
  onSelect: (conv: Conversation) => void
  onNew: () => void
  refreshTrigger: number
}

export function Sidebar({ currentId, onSelect, onNew, refreshTrigger }: Props) {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [loading, setLoading] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const data = await listConversations()
      setConversations(data)
    } catch {
      // ignore
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { load() }, [load, refreshTrigger])

  async function handleDelete(e: React.MouseEvent, id: string) {
    e.stopPropagation()
    try {
      await deleteConversation(id)
      setConversations(prev => prev.filter(c => c.id !== id))
    } catch {
      // ignore
    }
  }

  function formatDate(iso: string) {
    const d = new Date(iso)
    const now = new Date()
    const diff = now.getTime() - d.getTime()
    if (diff < 60_000) return 'just now'
    if (diff < 3_600_000) return `${Math.floor(diff / 60_000)}m ago`
    if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)}h ago`
    return d.toLocaleDateString()
  }

  return (
    <aside className="w-60 shrink-0 flex flex-col border-r border-nexus-border bg-nexus-surface h-full">
      {/* Header */}
      <div className="px-3 py-4 border-b border-nexus-border">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-6 h-6 rounded-lg bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-[10px] font-bold text-white">
            N
          </div>
          <span className="font-semibold text-sm text-nexus-text">NEXUS</span>
          <span className="text-[10px] text-nexus-muted bg-nexus-border rounded px-1.5 py-0.5 ml-auto">v1.0</span>
        </div>
        <button
          onClick={onNew}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg border border-nexus-border hover:border-indigo-500/50 hover:bg-indigo-500/5 text-nexus-muted hover:text-nexus-text text-xs transition-all"
        >
          <span className="text-base leading-none">+</span>
          New conversation
        </button>
      </div>

      {/* Agent legend */}
      <div className="px-3 py-3 border-b border-nexus-border">
        <p className="text-[10px] text-nexus-muted uppercase tracking-wider mb-2 font-medium">Agents</p>
        <div className="space-y-1">
          {[
            { name: '🔀 Router', desc: 'Query analysis & routing' },
            { name: '🔍 Search', desc: 'Web research & facts' },
            { name: '⚡ Code', desc: 'Engineering & dev' },
            { name: '📊 Data', desc: 'Stats & calculations' },
            { name: '✨ Synth', desc: 'Response synthesis' },
          ].map(a => (
            <div key={a.name} className="flex justify-between text-[11px]">
              <span className="text-nexus-text/80">{a.name}</span>
              <span className="text-nexus-muted">{a.desc}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Conversations */}
      <div className="flex-1 overflow-y-auto">
        <p className="px-3 pt-3 pb-1 text-[10px] text-nexus-muted uppercase tracking-wider font-medium">
          History
        </p>
        {loading && conversations.length === 0 && (
          <p className="px-3 text-xs text-nexus-muted">Loading…</p>
        )}
        {conversations.length === 0 && !loading && (
          <p className="px-3 text-xs text-nexus-muted">No conversations yet</p>
        )}
        {conversations.map(conv => (
          <button
            key={conv.id}
            onClick={() => onSelect(conv)}
            className={`w-full text-left px-3 py-2.5 group flex items-start justify-between gap-1 hover:bg-nexus-border/30 transition-colors
              ${currentId === conv.id ? 'bg-indigo-500/10 border-r-2 border-indigo-500' : ''}
            `}
          >
            <div className="min-w-0 flex-1">
              <p className="text-xs text-nexus-text truncate leading-tight">
                {conv.title ?? 'Untitled'}
              </p>
              <p className="text-[10px] text-nexus-muted mt-0.5">
                {conv.message_count} msg · {formatDate(conv.updated_at)}
              </p>
            </div>
            <button
              onClick={e => handleDelete(e, conv.id)}
              className="opacity-0 group-hover:opacity-60 hover:!opacity-100 text-nexus-muted hover:text-red-400 transition-all text-xs shrink-0 mt-0.5"
              title="Delete"
            >
              ✕
            </button>
          </button>
        ))}
      </div>
    </aside>
  )
}
