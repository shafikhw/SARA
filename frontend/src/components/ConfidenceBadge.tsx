/**
 * ConfidenceBadge — Visual confidence indicator with score and reason.
 */

import type { ConfidenceScore } from '../types';

interface ConfidenceBadgeProps {
  confidence: ConfidenceScore;
}

export function ConfidenceBadge({ confidence }: ConfidenceBadgeProps) {
  const level =
    confidence.score >= 75 ? 'high' :
    confidence.score >= 50 ? 'medium' : 'low';

  const icon =
    level === 'high' ? '🟢' :
    level === 'medium' ? '🟡' : '🔴';

  return (
    <div id="confidence-badge">
      <div className={`confidence-badge confidence-badge--${level}`}>
        <span>{icon}</span>
        <span>Confidence: {confidence.score}%</span>
      </div>
      {confidence.reason && (
        <div className="confidence-reason">{confidence.reason}</div>
      )}
    </div>
  );
}
