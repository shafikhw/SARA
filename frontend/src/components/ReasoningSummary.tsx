/**
 * ReasoningSummary — Collapsible "Why this answer?" panel.
 */

import { useState } from 'react';
import type { ReasoningSummary as ReasoningSummaryType } from '../types';

interface ReasoningSummaryProps {
  reasoning: ReasoningSummaryType;
}

export function ReasoningSummary({ reasoning }: ReasoningSummaryProps) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="reasoning-summary" id="reasoning-summary">
      <button
        className="reasoning-toggle"
        onClick={() => setIsOpen(!isOpen)}
        aria-expanded={isOpen}
      >
        <span>💡 Why this answer?</span>
        <span style={{ transition: 'transform 200ms', transform: isOpen ? 'rotate(180deg)' : 'none' }}>
          ▾
        </span>
      </button>
      {isOpen && (
        <div className="reasoning-content">
          {reasoning.request_type && (
            <div className="reasoning-item">
              <span className="reasoning-item-label">Request Type</span>
              <span className="reasoning-item-value">{reasoning.request_type}</span>
            </div>
          )}
          {reasoning.hazard_type && reasoning.hazard_type !== 'general' && (
            <div className="reasoning-item">
              <span className="reasoning-item-label">Hazard Type</span>
              <span className="reasoning-item-value">{reasoning.hazard_type}</span>
            </div>
          )}
          {reasoning.location_used && (
            <div className="reasoning-item">
              <span className="reasoning-item-label">Location</span>
              <span className="reasoning-item-value">{reasoning.location_used}</span>
            </div>
          )}
          <div className="reasoning-item">
            <span className="reasoning-item-label">Sources Checked</span>
            <span className="reasoning-item-value">{reasoning.sources_checked}</span>
          </div>
          {reasoning.confidence_drivers.length > 0 && (
            <div className="reasoning-item" style={{ gridColumn: '1 / -1' }}>
              <span className="reasoning-item-label">Confidence Drivers</span>
              <span className="reasoning-item-value">
                {reasoning.confidence_drivers.join(' · ')}
              </span>
            </div>
          )}
          {reasoning.uncertainties.length > 0 && (
            <div className="reasoning-item" style={{ gridColumn: '1 / -1' }}>
              <span className="reasoning-item-label">Uncertainties</span>
              <span className="reasoning-item-value" style={{ color: 'var(--color-warning)' }}>
                {reasoning.uncertainties.join(' · ')}
              </span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
