/**
 * API client for SARA backend.
 */

const API_BASE = 'http://localhost:8000';

/**
 * Fetch JSON from the API.
 */
export async function fetchJSON<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.status} ${response.statusText}`);
  }

  return response.json();
}

/**
 * Send a chat message and receive an SSE stream.
 * Returns an object with an async iterator and an abort function.
 */
export function streamChat(
  chatId: string,
  message: string,
  maxLatentVariables: number = 4,
  signal?: AbortSignal
): {
  stream: () => AsyncGenerator<{ event: string; data: string }>;
  abort: () => void;
} {
  const controller = new AbortController();
  const combinedSignal = signal || controller.signal;

  const stream = async function* () {
    const response = await fetch(`${API_BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ chat_id: chatId, message, max_latent_variables: maxLatentVariables }),
      signal: combinedSignal,
    });

    if (!response.ok) {
      throw new Error(`Chat API error: ${response.status}`);
    }

    const reader = response.body?.getReader();
    if (!reader) throw new Error('No response body');

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      let currentEvent = '';
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim();
        } else if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (currentEvent && data) {
            yield { event: currentEvent, data };
          }
        }
      }
    }
  };

  return {
    stream,
    abort: () => controller.abort(),
  };
}

/**
 * Delete a chat.
 */
export async function deleteChat(chatId: string): Promise<void> {
  await fetchJSON(`/api/chats/${chatId}`, { method: 'DELETE' });
}

/**
 * Continue an old chat (load into session memory).
 */
export async function continueChat(chatId: string) {
  return fetchJSON(`/api/chats/${chatId}/continue`, { method: 'POST' });
}
