import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ChatMessage } from '../types'
import { AgentBadge } from './AgentBadge'

interface Props {
  message: ChatMessage
}

export function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user'

  if (isUser) {
    return (
      <div className="flex justify-end animate-slide-up">
        <div className="max-w-[75%] bg-indigo-600 text-white rounded-2xl rounded-tr-sm px-4 py-3 text-sm leading-relaxed">
          {message.content}
        </div>
      </div>
    )
  }

  return (
    <div className="flex gap-3 animate-slide-up">
      {/* Avatar */}
      <div className="shrink-0 w-7 h-7 rounded-full bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center text-xs font-bold text-white mt-0.5">
        N
      </div>

      <div className="flex-1 min-w-0">
        {/* Content */}
        <div
          className={`text-sm text-nexus-text prose-nexus ${message.isStreaming && !message.content ? 'cursor-blink' : ''}`}
        >
          {message.content ? (
            <span className={message.isStreaming ? 'cursor-blink' : ''}>
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {message.content}
              </ReactMarkdown>
            </span>
          ) : (
            <span className="text-nexus-muted italic cursor-blink">Thinking</span>
          )}
        </div>

        {/* Agent attribution */}
        {!message.isStreaming && message.agentsUsed.length > 0 && (
          <div className="flex items-center gap-1.5 flex-wrap mt-2">
            <span className="text-[11px] text-nexus-muted">via</span>
            {message.agentsUsed.map(agent => (
              <AgentBadge
                key={agent}
                agent={agent}
                status="done"
                toolsUsed={message.agentOutputs[agent]?.tools_used}
                durationMs={message.agentOutputs[agent]?.duration_ms}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
