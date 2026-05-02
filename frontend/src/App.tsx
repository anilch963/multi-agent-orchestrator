import { useState, useCallback } from 'react'
import { Sidebar } from './components/Sidebar'
import { ChatWindow } from './components/ChatWindow'
import { useChat } from './hooks/useChat'
import type { Conversation } from './types'

export default function App() {
  const {
    messages,
    agentStates,
    isLoading,
    currentConversationId,
    sendMessage,
    stopGeneration,
    loadConversation,
    newChat,
  } = useChat()

  const [sidebarRefresh, setSidebarRefresh] = useState(0)

  const handleSend = useCallback((text: string) => {
    sendMessage(text)
    // Refresh sidebar after a short delay to show new conversation
    setTimeout(() => setSidebarRefresh(n => n + 1), 800)
  }, [sendMessage])

  const handleSelect = useCallback(async (conv: Conversation) => {
    await loadConversation(conv)
  }, [loadConversation])

  const handleNew = useCallback(() => {
    newChat()
  }, [newChat])

  return (
    <div className="flex h-full w-full overflow-hidden bg-nexus-bg">
      <Sidebar
        currentId={currentConversationId}
        onSelect={handleSelect}
        onNew={handleNew}
        refreshTrigger={sidebarRefresh}
      />
      <main className="flex-1 flex flex-col overflow-hidden">
        <ChatWindow
          messages={messages}
          agentStates={agentStates}
          isLoading={isLoading}
          onSend={handleSend}
          onStop={stopGeneration}
        />
      </main>
    </div>
  )
}
