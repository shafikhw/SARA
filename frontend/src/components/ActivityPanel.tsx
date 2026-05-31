/**
 * ActivityPanel — Shows live status steps while the assistant is working.
 */

import type { ActivityStep } from '../types';

interface ActivityPanelProps {
  steps: ActivityStep[];
  visible: boolean;
}

export function ActivityPanel({ steps, visible }: ActivityPanelProps) {
  if (!visible || steps.length === 0) return null;

  return (
    <div className="activity-panel" id="activity-panel">
      <div className="activity-title">🔄 Working on your request</div>
      {steps.map((step, index) => (
        <div
          key={`${step.step}-${index}`}
          className={`activity-step activity-step--${step.status}`}
        >
          <div className="activity-step-indicator">
            {step.status === 'done' ? '✓' : step.status === 'active' ? '●' : '○'}
          </div>
          <span className="activity-step-label">{step.label}</span>
        </div>
      ))}
    </div>
  );
}
