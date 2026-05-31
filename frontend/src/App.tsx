/**
 * App — Main application layout for SARA.
 */

import { useState, useCallback, useEffect } from 'react';
import { ChatHistorySidebar } from './components/ChatHistorySidebar';
import { ChatWindow } from './components/ChatWindow';
import { ChatInput } from './components/ChatInput';
import { Disclaimer } from './components/Disclaimer';
import { EmergencyBanner } from './components/EmergencyBanner';
import { useChat } from './hooks/useChat';
import { useChatHistory } from './hooks/useChatHistory';
import { fetchJSON, continueChat } from './api/client';
import type { ChatDetail } from './types';
import './App.css';

function generateId(): string {
  return `chat-${Date.now()}-${Math.random().toString(36).substring(2, 9)}`;
}

function App() {
  const [activeChatId, setActiveChatId] = useState<string | null>(null);
  const [chatTitle, setChatTitle] = useState('New Chat');
  const [maxLatentVars, setMaxLatentVars] = useState(() => {
    const saved = localStorage.getItem('sara_max_latent_vars');
    return saved ? parseInt(saved, 10) : 4;
  });

  const {
    messages,
    activitySteps,
    isStreaming,
    currentStreamContent,
    currentSources,
    currentReasoning,
    currentConfidence,
    currentLatentArtifact,
    latentStreamStatus,
    isEmergencyMode,
    sendMessage,
    cancelStream,
    setMessages,
    clearState,
  } = useChat();

  const {
    chats,
    loading: chatsLoading,
    refreshChats,
    removeChat,
  } = useChatHistory();

  // Persist max latent vars
  useEffect(() => {
    localStorage.setItem('sara_max_latent_vars', String(maxLatentVars));
  }, [maxLatentVars]);

  // Create a new chat
  const handleNewChat = useCallback(() => {
    const newId = generateId();
    setActiveChatId(newId);
    setChatTitle('New Chat');
    clearState();
  }, [clearState]);

  // Send a message
  const handleSend = useCallback(async (message: string) => {
    let chatId = activeChatId;
    if (!chatId) {
      chatId = generateId();
      setActiveChatId(chatId);
    }

    await sendMessage(chatId, message, maxLatentVars);
    // Refresh sidebar after message completes
    refreshChats();
  }, [activeChatId, sendMessage, refreshChats, maxLatentVars]);

  // Select an existing chat from sidebar
  const handleSelectChat = useCallback(async (chatId: string) => {
    if (chatId === activeChatId) return;

    setActiveChatId(chatId);
    clearState();

    try {
      // Load chat from backend and inject into session memory
      const chatData = await continueChat(chatId) as ChatDetail;
      setChatTitle(chatData.title);
      setMessages(chatData.messages);
    } catch (err) {
      console.error('Failed to load chat:', err);
      // Try just reading the chat
      try {
        const chatData = await fetchJSON<ChatDetail>(`/api/chats/${chatId}`);
        setChatTitle(chatData.title);
        setMessages(chatData.messages);
      } catch {
        console.error('Chat not found');
      }
    }
  }, [activeChatId, clearState, setMessages]);

  // Delete a chat
  const handleDeleteChat = useCallback(async (chatId: string) => {
    await removeChat(chatId);
    if (chatId === activeChatId) {
      setActiveChatId(null);
      clearState();
    }
  }, [activeChatId, removeChat, clearState]);

  // Initialize with empty state
  useEffect(() => {
    if (!activeChatId) {
      handleNewChat();
    }
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="app-layout">
      {/* Left Sidebar */}
      <ChatHistorySidebar
        chats={chats}
        activeChatId={activeChatId}
        onSelectChat={handleSelectChat}
        onNewChat={handleNewChat}
        onDeleteChat={handleDeleteChat}
        loading={chatsLoading}
      />

      {/* Main Chat Area */}
      <main className="main-area">
        {/* Emergency Banner */}
        <EmergencyBanner visible={isEmergencyMode} />

        {/* Header */}
        <div className="chat-header">
          <span className="chat-header-title">
            {chatTitle !== 'New Chat' ? chatTitle : 'SARA — Situational Assessment & Response Agent'}
          </span>
          <div className="chat-header-controls">
            <div className="latent-var-control" id="latent-var-control">
              <label className="latent-var-label" htmlFor="max-latent-slider">
                Max Latent Variables
              </label>
              <input
                id="max-latent-slider"
                type="range"
                min={1}
                max={8}
                value={maxLatentVars}
                onChange={(e) => setMaxLatentVars(parseInt(e.target.value, 10))}
                className="latent-var-slider"
                disabled={isStreaming}
              />
              <span className="latent-var-value">{maxLatentVars}</span>
            </div>
            <span style={{ fontSize: 'var(--font-size-xs)', color: 'var(--text-tertiary)' }}>
              📍 Beirut, Lebanon
            </span>
          </div>
        </div>

        {/* Messages */}
        <ChatWindow
          messages={messages}
          isStreaming={isStreaming}
          currentStreamContent={currentStreamContent}
          activitySteps={activitySteps}
          currentSources={currentSources}
          currentReasoning={currentReasoning}
          currentConfidence={currentConfidence}
          currentLatentArtifact={currentLatentArtifact}
          latentStreamStatus={latentStreamStatus}
          onSendPrompt={handleSend}
        />

        {/* Input */}
        <ChatInput
          onSend={handleSend}
          onCancel={cancelStream}
          isStreaming={isStreaming}
        />

        {/* Disclaimer */}
        <Disclaimer />
      </main>
    </div>
  );
}

export default App;
