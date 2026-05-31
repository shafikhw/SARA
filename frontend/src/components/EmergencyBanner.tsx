/**
 * EmergencyBanner — Red pulsing banner for emergency mode.
 */

interface EmergencyBannerProps {
  visible: boolean;
}

export function EmergencyBanner({ visible }: EmergencyBannerProps) {
  if (!visible) return null;

  return (
    <div className="emergency-banner" id="emergency-banner">
      <span className="emergency-banner-icon">🚨</span>
      <span>Emergency Mode — Prioritizing immediate safety guidance</span>
    </div>
  );
}
