import type { AgentState } from '../types'
import { AgentBadge } from './AgentBadge'

interface Props {
  agents: AgentState[]
}

const NODE_ORDER = ['router', 'search_agent', 'code_agent', 'data_agent', 'synthesizer']

export function AgentStatusPanel({ agents }: Props) {
  if (agents.length === 0) return null

  const sorted = [...agents].sort(
    (a, b) => NODE_ORDER.indexOf(a.name) - NODE_ORDER.indexOf(b.name)
  )

  return (
    <div className="flex items-center gap-2 flex-wrap px-4 py-2 bg-nexus-surface/50 border-b border-nexus-border animate-fade-in">
      <span className="text-xs text-nexus-muted font-medium shrink-0">Agents:</span>
      {sorted.map(agent => (
        <AgentBadge
          key={agent.name}
          agent={agent.name}
          status={agent.status}
          toolsUsed={agent.toolsUsed}
          durationMs={agent.durationMs}
        />
      ))}
    </div>
  )
}
