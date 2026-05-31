/**
 * LatentReasoningPanel — Interactive panel showing discovered latent variables,
 * complete dependency graph (X→Zi, X→Y, Zi→Y, Zi→Zj), and Bayesian confidence.
 */

import { useState, useMemo } from 'react';
import type { LatentReasoningArtifact, LatentNode, LatentEdge, BayesianResult } from '../types';

interface LatentReasoningPanelProps {
  artifact: LatentReasoningArtifact | null;
  streamStatus?: string;
  defaultExpanded?: boolean;
}

export function LatentReasoningPanel({
  artifact,
  streamStatus,
  defaultExpanded = false,
}: LatentReasoningPanelProps) {
  const [expanded, setExpanded] = useState(defaultExpanded);

  // Show skeleton while streaming
  if (!artifact && streamStatus) {
    return (
      <div className="latent-panel latent-panel--loading" id="latent-panel-loading">
        <button className="latent-toggle" onClick={() => setExpanded(!expanded)}>
          <span className="latent-toggle-label">
            <span className="latent-toggle-icon">🔬</span>
            Latent Reasoning
            <span className="latent-badge latent-badge--loading">discovering...</span>
          </span>
          <span className="latent-toggle-arrow">{expanded ? '▼' : '▶'}</span>
        </button>
        {expanded && (
          <div className="latent-body">
            <div className="latent-skeleton-row">
              <div className="latent-skeleton-icon pulse" />
              <div className="latent-skeleton-text pulse" />
            </div>
            <div className="latent-status-text">{streamStatus}</div>
            <div className="latent-skeleton-row">
              <div className="latent-skeleton-icon pulse" />
              <div className="latent-skeleton-text pulse" style={{ width: '70%' }} />
            </div>
            <div className="latent-skeleton-row">
              <div className="latent-skeleton-icon pulse" />
              <div className="latent-skeleton-text pulse" style={{ width: '55%' }} />
            </div>
          </div>
        )}
      </div>
    );
  }

  if (!artifact || (artifact.latent_nodes.length === 0 && !artifact.summary)) {
    return null;
  }

  const nodeCount = artifact.latent_nodes.length;
  const bayesian = artifact.bayesian_result;

  return (
    <div className="latent-panel" id="latent-panel">
      <button className="latent-toggle" onClick={() => setExpanded(!expanded)} id="latent-toggle-btn">
        <span className="latent-toggle-label">
          <span className="latent-toggle-icon">🔬</span>
          Latent Reasoning
          <span className="latent-badge">{nodeCount} variable{nodeCount !== 1 ? 's' : ''}</span>
          {bayesian && (
            <span className="latent-badge latent-badge--bayesian">
              P(Y|Z,X) = {bayesian.posterior_confidence_pct}%
            </span>
          )}
        </span>
        <span className="latent-toggle-arrow">{expanded ? '▼' : '▶'}</span>
      </button>

      {expanded && (
        <div className="latent-body">
          {/* Summary */}
          {artifact.summary && (
            <div className="latent-section">
              <div className="latent-section-title">Summary</div>
              <p className="latent-summary-text">{artifact.summary}</p>
            </div>
          )}

          {/* Aggregated X Node */}
          {artifact.observed_input && (
            <div className="latent-section">
              <div className="latent-section-title">Observed Evidence (X)</div>
              <NodeCard node={artifact.observed_input} />
            </div>
          )}

          {/* Latent Variables */}
          {artifact.latent_nodes.length > 0 && (
            <div className="latent-section">
              <div className="latent-section-title">
                Discovered Latent Variables (Z)
                <span className="latent-count-badge">{nodeCount} / {artifact.max_latent_variables}</span>
              </div>
              <div className="latent-nodes-grid">
                {artifact.latent_nodes.map((node) => (
                  <NodeCard
                    key={node.id}
                    node={node}
                    posterior={bayesian?.latent_posteriors?.[node.id]}
                    contribution={bayesian?.contributions?.[node.id]}
                  />
                ))}
              </div>
            </div>
          )}

          {/* Complete Dependency Graph */}
          {artifact.edges.length > 0 && (
            <div className="latent-section">
              <div className="latent-section-title">Dependency Graph</div>
              <DAGGraph
                observedInput={artifact.observed_input}
                latentNodes={artifact.latent_nodes}
                outputNode={artifact.output_node}
                edges={artifact.edges}
              />
            </div>
          )}

          {/* Bayesian Confidence Breakdown */}
          {bayesian && (
            <div className="latent-section">
              <div className="latent-section-title">Bayesian Confidence</div>
              <BayesianBreakdown bayesian={bayesian} latentNodes={artifact.latent_nodes} />
            </div>
          )}

          {/* Confidence Driver Summary */}
          {artifact.confidence_driver_summary && (
            <div className="latent-section">
              <div className="latent-section-title">Influence on Confidence</div>
              <p className="latent-confidence-text">{artifact.confidence_driver_summary}</p>
            </div>
          )}

          {/* Uncertainty Notes */}
          {artifact.uncertainty_notes.length > 0 && (
            <div className="latent-section">
              <div className="latent-section-title">Uncertainty Notes</div>
              <ul className="latent-uncertainty-list">
                {artifact.uncertainty_notes.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}


/* ========== Node Card ========== */

function NodeCard({
  node,
  posterior,
  contribution,
}: {
  node: LatentNode;
  posterior?: number;
  contribution?: number;
}) {
  const typeColor = {
    observed_input: 'var(--color-info)',
    latent: 'var(--accent-secondary)',
    output: 'var(--color-success)',
    confidence_driver: 'var(--color-warning)',
  }[node.node_type] || 'var(--text-tertiary)';

  const typeLabel = {
    observed_input: 'X',
    latent: 'Z',
    output: 'Y',
    confidence_driver: 'P(Y)',
  }[node.node_type] || node.node_type;

  const displayScore = posterior !== undefined ? posterior : node.relevance_score;
  const scoreLabel = posterior !== undefined
    ? `P(Z|X) = ${Math.round(posterior * 100)}%`
    : `${Math.round(node.relevance_score * 100)}%`;

  return (
    <div className="latent-node-card">
      <div className="latent-node-header">
        <span className="latent-node-name">{node.name}</span>
        <span className="latent-node-type" style={{ color: typeColor, borderColor: typeColor }}>
          {typeLabel}
        </span>
      </div>
      <p className="latent-node-desc">{node.description}</p>
      <div className="latent-node-relevance">
        <div
          className="latent-node-relevance-bar"
          style={{
            width: `${Math.round(displayScore * 100)}%`,
            background: typeColor,
          }}
        />
        <span className="latent-node-relevance-label">{scoreLabel}</span>
      </div>
      {contribution !== undefined && Math.abs(contribution) > 0.001 && (
        <div className="latent-node-contribution">
          <span className={`latent-contrib-value ${contribution > 0 ? 'positive' : 'negative'}`}>
            {contribution > 0 ? '+' : ''}{Math.round(contribution * 100)}%
          </span>
          <span className="latent-contrib-label">contribution to P(Y)</span>
        </div>
      )}
    </div>
  );
}


/* ========== Bayesian Confidence Breakdown ========== */

function BayesianBreakdown({
  bayesian,
  latentNodes,
}: {
  bayesian: BayesianResult;
  latentNodes: LatentNode[];
}) {
  const pct = bayesian.posterior_confidence_pct;
  const barColor = pct >= 70 ? '#22c55e' : pct >= 40 ? '#f59e0b' : '#ef4444';

  // Sort contributions by absolute value
  const sortedContribs = Object.entries(bayesian.contributions)
    .sort(([, a], [, b]) => Math.abs(b) - Math.abs(a));

  return (
    <div className="bayesian-card">
      {/* Posterior bar */}
      <div className="bayesian-posterior">
        <div className="bayesian-posterior-label">
          <span>P(Y | Z, X)</span>
          <span className="bayesian-posterior-value" style={{ color: barColor }}>{pct}%</span>
        </div>
        <div className="bayesian-posterior-bar-bg">
          <div
            className="bayesian-posterior-bar"
            style={{ width: `${pct}%`, background: barColor }}
          />
        </div>
      </div>

      {/* Direct X→Y */}
      <div className="bayesian-row">
        <span className="bayesian-row-label">X → Y direct</span>
        <span className="bayesian-row-value">{Math.round(bayesian.x_direct_contribution * 100)}%</span>
      </div>

      {/* Per-variable contributions */}
      {sortedContribs.length > 0 && (
        <div className="bayesian-contributions">
          <div className="bayesian-contrib-header">Variable Contributions</div>
          {sortedContribs.map(([zId, contrib]) => {
            const node = latentNodes.find(n => n.id === zId);
            const name = node?.name || zId;
            const posterior = bayesian.latent_posteriors[zId];
            return (
              <div key={zId} className="bayesian-contrib-row">
                <span className="bayesian-contrib-name" title={zId}>{name}</span>
                {posterior !== undefined && (
                  <span className="bayesian-contrib-posterior">P={Math.round(posterior * 100)}%</span>
                )}
                <span className={`bayesian-contrib-delta ${contrib > 0 ? 'positive' : 'negative'}`}>
                  {contrib > 0 ? '+' : ''}{(contrib * 100).toFixed(1)}%
                </span>
              </div>
            );
          })}
        </div>
      )}

      {/* Computation log */}
      {bayesian.computation_log.length > 0 && (
        <div className="bayesian-log">
          {bayesian.computation_log.map((entry, i) => (
            <div key={i} className="bayesian-log-entry">{entry}</div>
          ))}
        </div>
      )}
    </div>
  );
}


/* ========== DAG Graph (SVG) — complete X→Z→Y structure ========== */

interface DAGGraphProps {
  observedInput: LatentNode | null;
  latentNodes: LatentNode[];
  outputNode: LatentNode | null;
  edges: LatentEdge[];
}

function DAGGraph({ observedInput, latentNodes, outputNode, edges }: DAGGraphProps) {
  const { positions, width, height, allNodes } = useMemo(() => {
    const pos: Record<string, { x: number; y: number; type: string }> = {};
    const PAD = 24;
    const NODE_W = 88;
    const NODE_H = 28;
    const COL_GAP = 140;
    const ROW_GAP = 44;

    const nLatent = latentNodes.length;
    const totalLatentH = nLatent * NODE_H + (nLatent - 1) * (ROW_GAP - NODE_H);
    const centerY = Math.max(totalLatentH, 80) / 2 + PAD;

    // Column 0: X (single node, vertically centered)
    if (observedInput) {
      pos[observedInput.id] = { x: PAD, y: centerY - NODE_H / 2, type: 'observed_input' };
    }

    // Column 1: Z₁...Zₙ
    latentNodes.forEach((n, i) => {
      const yStart = centerY - totalLatentH / 2;
      pos[n.id] = { x: PAD + COL_GAP, y: yStart + i * ROW_GAP, type: 'latent' };
    });

    // Column 2: Y (centered)
    if (outputNode) {
      pos[outputNode.id] = { x: PAD + COL_GAP * 2, y: centerY - NODE_H / 2, type: 'output' };
    }

    const allY = Object.values(pos).map(p => p.y);
    const maxY = Math.max(...allY, 60) + NODE_H + PAD;
    const w = PAD * 2 + COL_GAP * 2 + NODE_W;
    const h = Math.max(maxY, 100);

    const nodes: LatentNode[] = [
      ...(observedInput ? [observedInput] : []),
      ...latentNodes,
      ...(outputNode ? [outputNode] : []),
    ];

    return { positions: pos, width: w, height: h, allNodes: nodes };
  }, [observedInput, latentNodes, outputNode]);

  const colorForType = (type: string) => ({
    observed_input: '#3b82f6',
    latent: '#8b5cf6',
    output: '#22c55e',
    confidence_driver: '#f59e0b',
  }[type] || '#64748b');

  const colorForInfluence = (level: string) => ({
    high: '#22c55e',
    medium: '#f59e0b',
    low: '#64748b',
  }[level] || '#64748b');

  const NODE_W = 88;
  const NODE_H = 28;

  return (
    <div className="latent-graph-container">
      <svg className="latent-graph-svg" width={width} height={height} viewBox={`0 0 ${width} ${height}`}>
        <defs>
          <marker id="arr-high" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="#22c55e" />
          </marker>
          <marker id="arr-medium" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="#f59e0b" />
          </marker>
          <marker id="arr-low" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="#64748b" />
          </marker>
        </defs>

        {/* Edges */}
        {edges.map((edge, idx) => {
          const from = positions[edge.source];
          const to = positions[edge.target];
          if (!from || !to) return null;

          const color = colorForInfluence(edge.influence_level);
          const fromType = allNodes.find(n => n.id === edge.source)?.node_type;
          const toType = allNodes.find(n => n.id === edge.target)?.node_type;

          // Determine attachment points based on column positions
          let x1 = from.x + NODE_W;
          let y1 = from.y + NODE_H / 2;
          let x2 = to.x;
          let y2 = to.y + NODE_H / 2;

          // Zi→Zj edges (same column): curve around
          const isZZ = fromType === 'latent' && toType === 'latent';

          if (isZZ) {
            const midX = from.x + NODE_W + 20;
            return (
              <g key={idx}>
                <path
                  d={`M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2 + NODE_W} ${y2}`}
                  fill="none"
                  stroke={color}
                  strokeWidth={edge.influence_level === 'high' ? 2 : 1}
                  strokeOpacity={0.6}
                  strokeDasharray={edge.influence_level === 'low' ? '4,3' : 'none'}
                  markerEnd={`url(#arr-${edge.influence_level})`}
                />
                <title>{edge.source} → {edge.target}: {edge.explanation}</title>
              </g>
            );
          }

          return (
            <g key={idx}>
              <line
                x1={x1} y1={y1}
                x2={x2 - 4} y2={y2}
                stroke={color}
                strokeWidth={edge.influence_level === 'high' ? 2 : 1}
                strokeOpacity={0.7}
                strokeDasharray={edge.influence_level === 'low' ? '4,3' : 'none'}
                markerEnd={`url(#arr-${edge.influence_level})`}
              />
              <title>{edge.source} → {edge.target}: {edge.explanation}</title>
            </g>
          );
        })}

        {/* Nodes */}
        {allNodes.map((node) => {
          const p = positions[node.id];
          if (!p) return null;
          const color = colorForType(p.type);
          const label = node.name.length > 12 ? node.name.slice(0, 11) + '…' : node.name;

          return (
            <g key={node.id}>
              <rect
                x={p.x} y={p.y}
                width={NODE_W} height={NODE_H}
                rx={6}
                fill={color + '22'}
                stroke={color}
                strokeWidth={1.5}
              />
              <text
                x={p.x + NODE_W / 2} y={p.y + NODE_H / 2 + 4}
                textAnchor="middle"
                fontSize={9}
                fill="var(--text-primary)"
                fontFamily="var(--font-family)"
              >
                {label}
              </text>
              <title>{node.description}</title>
            </g>
          );
        })}
      </svg>

      {/* Legend */}
      <div className="latent-graph-legend">
        <span className="latent-legend-item"><span className="latent-legend-dot" style={{ background: '#3b82f6' }} />X</span>
        <span className="latent-legend-item"><span className="latent-legend-dot" style={{ background: '#8b5cf6' }} />Z</span>
        <span className="latent-legend-item"><span className="latent-legend-dot" style={{ background: '#22c55e' }} />Y</span>
        <span className="latent-legend-sep">|</span>
        <span className="latent-legend-item"><span className="latent-legend-line" style={{ background: '#22c55e' }} />High</span>
        <span className="latent-legend-item"><span className="latent-legend-line" style={{ background: '#f59e0b' }} />Med</span>
        <span className="latent-legend-item"><span className="latent-legend-line" style={{ background: '#64748b' }} />Low</span>
      </div>

      {/* Edge table */}
      {edges.length > 0 && (
        <div className="latent-edge-table">
          {edges.map((e, i) => (
            <div key={i} className="latent-edge-row">
              <span className="latent-edge-source">{e.source}</span>
              <span className="latent-edge-arrow" style={{ color: colorForInfluence(e.influence_level) }}>→</span>
              <span className="latent-edge-target">{e.target}</span>
              <span className="latent-edge-explain">{e.explanation}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
