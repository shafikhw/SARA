/**
 * SourceCard — Compact source reference with credibility badge.
 */

import type { Source } from '../types';

interface SourceCardProps {
  source: Source;
}

function getCredibilityBadge(credibility: string): { label: string; className: string } {
  switch (credibility) {
    case 'official':
      return { label: 'Official', className: 'source-card-badge--official' };
    case 'humanitarian':
      return { label: 'Humanitarian', className: 'source-card-badge--humanitarian' };
    case 'news_major':
      return { label: 'News', className: 'source-card-badge--news' };
    default:
      return { label: 'Source', className: 'source-card-badge--other' };
  }
}

function getDomain(url: string): string {
  try {
    return new URL(url).hostname.replace('www.', '');
  } catch {
    return url;
  }
}

export function SourceCard({ source }: SourceCardProps) {
  const badge = getCredibilityBadge(source.credibility);

  return (
    <a
      className="source-card"
      href={source.url}
      target="_blank"
      rel="noopener noreferrer"
      title={source.title || source.url}
    >
      <span className={`source-card-badge ${badge.className}`}>{badge.label}</span>
      <span className="source-card-title">
        {source.source_name || getDomain(source.url) || source.title}
      </span>
    </a>
  );
}

interface SourceListProps {
  sources: Source[];
}

export function SourceList({ sources }: SourceListProps) {
  if (!sources || sources.length === 0) return null;

  // Deduplicate by URL
  const unique = sources.filter(
    (s, i, arr) => arr.findIndex(x => x.url === s.url) === i
  );

  return (
    <div className="sources-list" id="source-list">
      {unique.slice(0, 6).map((source, idx) => (
        <SourceCard key={`${source.url}-${idx}`} source={source} />
      ))}
    </div>
  );
}
