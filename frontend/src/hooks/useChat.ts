/**
 * Hook for managing chat state and SSE streaming.
 */

import { useState, useCallback, useRef } from 'react';
import type { Message, ActivityStep, ReasoningSummary, ConfidenceScore, Source, LatentReasoningArtifact } from '../types';
import { streamChat } from '../api/client';

interface UseChatReturn {
  messages: Message[];
  activitySteps: ActivityStep[];
  isStreaming: boolean;
  currentStreamContent: string;
  currentSources: Source[];
  currentReasoning: ReasoningSummary | null;
  currentConfidence: ConfidenceScore | null;
  currentLatentArtifact: LatentReasoningArtifact | null;
  latentStreamStatus: string;
  isEmergencyMode: boolean;
  sendMessage: (chatId: string, message: string, maxLatentVars?: number) => Promise<void>;
  cancelStream: () => void;
  setMessages: React.Dispatch<React.SetStateAction<Message[]>>;
  clearState: () => void;
}

export function useChat(): UseChatReturn {
  const [messages, setMessages] = useState<Message[]>([]);
  const [activitySteps, setActivitySteps] = useState<ActivityStep[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentStreamContent, setCurrentStreamContent] = useState('');
  const [currentSources, setCurrentSources] = useState<Source[]>([]);
  const [currentReasoning, setCurrentReasoning] = useState<ReasoningSummary | null>(null);
  const [currentConfidence, setCurrentConfidence] = useState<ConfidenceScore | null>(null);
  const [currentLatentArtifact, setCurrentLatentArtifact] = useState<LatentReasoningArtifact | null>(null);
  const [latentStreamStatus, setLatentStreamStatus] = useState('');
  const [isEmergencyMode, setIsEmergencyMode] = useState(false);
  const abortRef = useRef<(() => void) | null>(null);
  const chatTitleCallbackRef = useRef<((title: string) => void) | null>(null);

  const clearState = useCallback(() => {
    setMessages([]);
    setActivitySteps([]);
    setCurrentStreamContent('');
    setCurrentSources([]);
    setCurrentReasoning(null);
    setCurrentConfidence(null);
    setCurrentLatentArtifact(null);
    setLatentStreamStatus('');
    setIsEmergencyMode(false);
    setIsStreaming(false);
  }, []);

  const cancelStream = useCallback(() => {
    if (abortRef.current) {
      abortRef.current();
      abortRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  const updateActivityStep = useCallback((step: string, label: string, status: 'active' | 'done') => {
    setActivitySteps(prev => {
      const existing = prev.find(s => s.step === step);
      if (existing) {
        return prev.map(s => (s.step === step ? { ...s, status, label } : s));
      }
      return [...prev, { step, label, status }];
    });
  }, []);

  const sendMessage = useCallback(async (chatId: string, message: string, maxLatentVars: number = 4) => {
    // Add user message immediately
    const userMessage: Message = {
      id: `user-${Date.now()}`,
      chat_id: chatId,
      role: 'user',
      content: message,
      timestamp: new Date().toISOString(),
      sources: [],
      tool_events: [],
      response_mode: '',
      hazard_type: '',
    };

    setMessages(prev => [...prev, userMessage]);
    setIsStreaming(true);
    setCurrentStreamContent('');
    setActivitySteps([]);
    setCurrentSources([]);
    setCurrentReasoning(null);
    setCurrentConfidence(null);
    setCurrentLatentArtifact(null);
    setLatentStreamStatus('');
    setIsEmergencyMode(false);

    const { stream, abort } = streamChat(chatId, message, maxLatentVars);
    abortRef.current = abort;

    let accumulatedContent = '';
    let sources: Source[] = [];
    let reasoning: ReasoningSummary | null = null;
    let confidence: ConfidenceScore | null = null;
    let latentArtifact: LatentReasoningArtifact | null = null;
    let chatTitle = '';

    try {
      for await (const { event, data } of stream()) {
        let parsed;
        try {
          parsed = JSON.parse(data);
        } catch {
          continue;
        }

        switch (event) {
          case 'activity':
            updateActivityStep(
              parsed.step || '',
              parsed.label || '',
              parsed.status || 'active'
            );
            // Check for emergency mode
            if (parsed.label?.toLowerCase().includes('emergency')) {
              setIsEmergencyMode(true);
            }
            break;

          case 'token':
            accumulatedContent += parsed.content || '';
            setCurrentStreamContent(accumulatedContent);
            break;

          case 'sources':
            if (Array.isArray(parsed.data)) {
              sources = parsed.data;
              setCurrentSources(sources);
            }
            break;

          case 'reasoning':
            if (parsed.data) {
              reasoning = parsed.data;
              setCurrentReasoning(reasoning);
            }
            break;

          case 'confidence':
            confidence = {
              score: parsed.score || 50,
              reason: parsed.reason || '',
            };
            setCurrentConfidence(confidence);
            break;

          case 'chat_title':
            chatTitle = parsed.title || '';
            if (chatTitleCallbackRef.current) {
              chatTitleCallbackRef.current(chatTitle);
            }
            break;

          case 'latent_progress':
            setLatentStreamStatus(parsed.status || '');
            break;

          case 'latent_artifact':
            if (parsed.data) {
              latentArtifact = parsed.data as LatentReasoningArtifact;
              setCurrentLatentArtifact(latentArtifact);
              setLatentStreamStatus('');
            }
            break;

          case 'tool_call':
            break;

          case 'tool_result':
            break;

          case 'done':
            break;

          case 'error':
            console.error('Stream error:', parsed.message);
            break;
        }
      }
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        console.error('Stream failed:', err);
      }
    }

    // Finalize — add assistant message to list
    if (accumulatedContent) {
      const assistantMessage: Message = {
        id: `assistant-${Date.now()}`,
        chat_id: chatId,
        role: 'assistant',
        content: accumulatedContent,
        timestamp: new Date().toISOString(),
        confidence: confidence || undefined,
        sources,
        tool_events: [],
        reasoning_summary: reasoning || undefined,
        latent_reasoning: latentArtifact || undefined,
        response_mode: reasoning?.response_mode || '',
        hazard_type: reasoning?.hazard_type || '',
      };

      setMessages(prev => [...prev, assistantMessage]);
    }

    setCurrentStreamContent('');
    setIsStreaming(false);
    abortRef.current = null;
  }, [updateActivityStep]);

  return {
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
  };
}
