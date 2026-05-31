/**
 * MessageBubble — Renders a single chat message with actions, sources, latent reasoning, and confidence.
 */

import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import type { Message } from '../types';
import { ReasoningSummary } from './ReasoningSummary';
import { LatentReasoningPanel } from './LatentReasoningPanel';
import { SourceList } from './SourceCard';
import { ConfidenceBadge } from './ConfidenceBadge';
import { useState } from 'react';

interface MessageBubbleProps {
  message: Message;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const [copied, setCopied] = useState(false);
  const isUser = message.role === 'user';

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  return (
    <div className={`message message--${message.role}`} id={`message-${message.id}`}>
      <div className="message-avatar">
        {isUser ? '👤' : '🛡️'}
      </div>
      <div>
        <div className="message-content">
          {isUser ? (
            <span>{message.content}</span>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {/* Assistant extras */}
        {!isUser && (
          <>
            {/* Latent Reasoning Panel */}
            {message.latent_reasoning && (
              <LatentReasoningPanel
                artifact={message.latent_reasoning}
                defaultExpanded={false}
              />
            )}

            {/* Reasoning Summary */}
            {message.reasoning_summary && (
              <ReasoningSummary reasoning={message.reasoning_summary} />
            )}

            {/* Sources */}
            {message.sources && message.sources.length > 0 && (
              <SourceList sources={message.sources} />
            )}

            {/* Confidence */}
            {message.confidence && (
              <ConfidenceBadge confidence={message.confidence} />
            )}

            {/* Actions */}
            <div className="message-actions">
              <button className="message-action-btn" onClick={handleCopy}>
                {copied ? '✓ Copied' : '📋 Copy'}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

/**
 * StreamingMessage — Shows the currently streaming assistant response.
 */
interface StreamingMessageProps {
  content: string;
}

export function StreamingMessage({ content }: StreamingMessageProps) {
  if (!content) return null;

  return (
    <div className="message message--assistant">
      <div className="message-avatar">🛡️</div>
      <div>
        <div className="message-content streaming-cursor">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {content}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  );
}
