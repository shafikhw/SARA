/**
 * ChatWindow — Main chat area with messages, activity panel, latent reasoning, and streaming.
 */

import { useEffect, useRef } from 'react';
import type { Message } from '../types';
import { MessageBubble, StreamingMessage } from './MessageBubble';
import { ActivityPanel } from './ActivityPanel';
import { LatentReasoningPanel } from './LatentReasoningPanel';
import { SourceList } from './SourceCard';
import { ConfidenceBadge } from './ConfidenceBadge';
import { ReasoningSummary } from './ReasoningSummary';
import type { ActivityStep, Source, ReasoningSummary as ReasoningType, ConfidenceScore, LatentReasoningArtifact } from '../types';

interface ChatWindowProps {
  messages: Message[];
  isStreaming: boolean;
  currentStreamContent: string;
  activitySteps: ActivityStep[];
  currentSources: Source[];
  currentReasoning: ReasoningType | null;
  currentConfidence: ConfidenceScore | null;
  currentLatentArtifact: LatentReasoningArtifact | null;
  latentStreamStatus: string;
  onSendPrompt: (message: string) => void;
}

const WELCOME_PROMPTS = [
  {
    icon: '🌍',
    text: 'What disasters are most likely to affect my area?',
  },
  {
    icon: '📦',
    text: 'What should I prepare at home before an earthquake?',
  },
  {
    icon: '🚨',
    text: 'There is shelling nearby, what do I do right now?',
  },
  {
    icon: '🏥',
    text: 'Where is the nearest shelter or hospital?',
  },
  {
    icon: '📡',
    text: 'What is happening right now in my area?',
  },
  {
    icon: '🔍',
    text: 'Is it true that the airport road is closed?',
  },
];

export function ChatWindow({
  messages,
  isStreaming,
  currentStreamContent,
  activitySteps,
  currentSources,
  currentReasoning,
  currentConfidence,
  currentLatentArtifact,
  latentStreamStatus,
  onSendPrompt,
}: ChatWindowProps) {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, currentStreamContent, activitySteps, currentLatentArtifact, latentStreamStatus]);

  const isEmpty = messages.length === 0 && !isStreaming;

  if (isEmpty) {
    return (
      <div className="chat-messages">
        <div className="welcome-screen">
          <div className="welcome-icon">🛡️</div>
          <h1 className="welcome-title">SARA</h1>
          <p className="welcome-subtitle">
            Your situational assessment & response agent for Beirut, Lebanon.
            Ask about preparedness, real-time safety, recovery, or verify information.
          </p>
          <div className="welcome-prompts">
            {WELCOME_PROMPTS.map((prompt, idx) => (
              <button
                key={idx}
                className="welcome-prompt"
                onClick={() => onSendPrompt(prompt.text)}
                id={`welcome-prompt-${idx}`}
              >
                <div className="welcome-prompt-icon">{prompt.icon}</div>
                <div className="welcome-prompt-text">{prompt.text}</div>
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="chat-messages" id="chat-messages">
      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}

      {/* Streaming state */}
      {isStreaming && (
        <>
          {/* Activity Panel */}
          <ActivityPanel steps={activitySteps} visible={isStreaming && activitySteps.length > 0} />

          {/* Latent Reasoning Panel (live, during streaming) */}
          {(currentLatentArtifact || latentStreamStatus) && (
            <div style={{ maxWidth: '85%' }}>
              <LatentReasoningPanel
                artifact={currentLatentArtifact}
                streamStatus={latentStreamStatus}
                defaultExpanded={true}
              />
            </div>
          )}

          {/* Streaming content */}
          {currentStreamContent && (
            <>
              <StreamingMessage content={currentStreamContent} />
              
              {/* Live reasoning */}
              {currentReasoning && (
                <div style={{ maxWidth: '85%' }}>
                  <ReasoningSummary reasoning={currentReasoning} />
                </div>
              )}

              {/* Live sources */}
              {currentSources.length > 0 && (
                <div style={{ maxWidth: '85%' }}>
                  <SourceList sources={currentSources} />
                </div>
              )}

              {/* Live confidence */}
              {currentConfidence && (
                <div style={{ maxWidth: '85%' }}>
                  <ConfidenceBadge confidence={currentConfidence} />
                </div>
              )}
            </>
          )}

          {/* Loading indicator when no content yet */}
          {!currentStreamContent && !currentLatentArtifact && !latentStreamStatus && (
            <div className="message message--assistant">
              <div className="message-avatar">🛡️</div>
              <div className="message-content">
                <div className="loading-dots">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          )}
        </>
      )}

      <div ref={messagesEndRef} />
    </div>
  );
}
