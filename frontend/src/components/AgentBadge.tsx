import type { AgentName, AgentStatus } from '../types'

const AGENT_CONFIG: Record<string, { label: string; color: string; icon: string }> = {
  search: { label: 'Search', color: 'bg-blue-500/15 text-blue-300 border-blue-500/30', icon: '🔍' },
  code: { label: 'Code', color: 'bg-purple-500/15 text-purple-300 border-purple-500/30', icon: '⚡' },
  data: { label: 'Data', color: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30', icon: '📊' },
  router: { label: 'Router', color: 'bg-orange-500/15 text-orange-300 border-orange-500/30', icon: '🔀' },
  synthesizer: { label: 'Synthesizer', color: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30', icon: '✨' },
  search_agent: { label: 'Search', color: 'bg-blue-500/15 text-blue-300 border-blue-500/30', icon: '🔍' },
  code_agent: { label: 'Code', color: 'bg-purple-500/15 text-purple-300 border-purple-500/30', icon: '⚡' },
  data_agent: { label: 'Data', color: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30', icon: '📊' },
}

interface Props {
  agent: AgentName | string
  status?: AgentStatus
  toolsUsed?: string[]
  durationMs?: number
  size?: 'sm' | 'md'
}

export function AgentBadge({ agent, status, toolsUsed, durationMs, size = 'sm' }: Props) {
  const cfg = AGENT_CONFIG[agent] ?? { label: agent, color: 'bg-slate-500/15 text-slate-300 border-slate-500/30', icon: '🤖' }
  const isRunning = status === 'running'

  return (
    <span
      className={`inline-flex items-center gap-1.5 border rounded-full font-medium transition-all
        ${cfg.color}
        ${size === 'sm' ? 'text-xs px-2 py-0.5' : 'text-sm px-3 py-1'}
        ${isRunning ? 'opacity-100' : 'opacity-90'}
      `}
    >
      {isRunning ? (
        <span className="spinner" style={{ color: 'currentColor' }} />
      ) : (
        <span>{cfg.icon}</span>
      )}
      <span>{cfg.label}</span>
      {durationMs != null && durationMs > 0 && status === 'done' && (
        <span className="opacity-60 text-[10px]">{(durationMs / 1000).toFixed(1)}s</span>
      )}
      {toolsUsed && toolsUsed.length > 0 && status === 'done' && (
        <span className="opacity-60 text-[10px]">· {toolsUsed.join(', ')}</span>
      )}
    </span>
  )
}
