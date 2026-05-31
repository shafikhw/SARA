/**
 * ChatHistorySidebar — Left sidebar listing saved chats.
 */

import type { ChatSummary } from '../types';

interface ChatHistorySidebarProps {
  chats: ChatSummary[];
  activeChatId: string | null;
  onSelectChat: (chatId: string) => void;
  onNewChat: () => void;
  onDeleteChat: (chatId: string) => void;
  loading: boolean;
}

function formatTime(isoString: string): string {
  try {
    const date = new Date(isoString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  } catch {
    return '';
  }
}

export function ChatHistorySidebar({
  chats,
  activeChatId,
  onSelectChat,
  onNewChat,
  onDeleteChat,
  loading,
}: ChatHistorySidebarProps) {
  return (
    <aside className="sidebar" id="chat-sidebar">
      <div className="sidebar-header">
        <div className="sidebar-logo">🛡️</div>
        <span className="sidebar-title">SARA</span>
      </div>

      <button className="new-chat-btn" onClick={onNewChat} id="new-chat-btn">
        <span>＋</span>
        <span>New Chat</span>
      </button>

      <div className="chat-list" id="chat-list">
        {loading ? (
          <div className="empty-state">
            <div className="loading-dots">
              <span></span>
              <span></span>
              <span></span>
            </div>
          </div>
        ) : chats.length === 0 ? (
          <div className="empty-state">
            <span>💬</span>
            <span>No chats yet</span>
          </div>
        ) : (
          chats.map((chat) => (
            <div
              key={chat.id}
              className={`chat-list-item ${chat.id === activeChatId ? 'active' : ''}`}
              onClick={() => onSelectChat(chat.id)}
              id={`chat-item-${chat.id}`}
            >
              <span className="chat-list-item-title">{chat.title}</span>
              <span className="chat-list-item-time">{formatTime(chat.updated_at)}</span>
              <button
                className="chat-list-item-delete"
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteChat(chat.id);
                }}
                title="Delete chat"
              >
                ✕
              </button>
            </div>
          ))
        )}
      </div>
    </aside>
  );
}
