/**
 * Hook for managing chat history sidebar.
 */

import { useState, useEffect, useCallback } from 'react';
import type { ChatSummary } from '../types';
import { fetchJSON, deleteChat as apiDeleteChat } from '../api/client';

interface UseChatHistoryReturn {
  chats: ChatSummary[];
  loading: boolean;
  refreshChats: () => Promise<void>;
  removeChat: (chatId: string) => Promise<void>;
}

export function useChatHistory(): UseChatHistoryReturn {
  const [chats, setChats] = useState<ChatSummary[]>([]);
  const [loading, setLoading] = useState(true);

  const refreshChats = useCallback(async () => {
    try {
      setLoading(true);
      const data = await fetchJSON<ChatSummary[]>('/api/chats');
      setChats(data);
    } catch (err) {
      console.error('Failed to fetch chats:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  const removeChat = useCallback(async (chatId: string) => {
    try {
      await apiDeleteChat(chatId);
      setChats(prev => prev.filter(c => c.id !== chatId));
    } catch (err) {
      console.error('Failed to delete chat:', err);
    }
  }, []);

  useEffect(() => {
    refreshChats();
  }, [refreshChats]);

  return {
    chats,
    loading,
    refreshChats,
    removeChat,
  };
}
