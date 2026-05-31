/* TypeScript interfaces for the SARA application */

export interface Source {
  title: string;
  url: string;
  snippet: string;
  source_name: string;
  published_date: string;
  credibility: string;
  relevance_score: number;
}

export interface ToolEvent {
  tool_name: string;
  arguments: Record<string, unknown>;
  result_summary: string;
  timestamp: string;
  duration_ms: number;
}

export interface ReasoningSummary {
  request_type: string;
  hazard_type: string;
  location_used: string;
  sources_checked: number;
  confidence_drivers: string[];
  uncertainties: string[];
  response_mode: string;
}

export interface ConfidenceScore {
  score: number;
  reason: string;
}

// === Latent Discovery Types ===

export interface LatentNode {
  id: string;
  name: string;
  description: string;
  relevance_score: number;
  node_type: 'observed_input' | 'latent' | 'output' | 'confidence_driver';
}

export interface LatentEdge {
  source: string;
  target: string;
  explanation: string;
  influence_level: 'low' | 'medium' | 'high';
}

export interface BayesianResult {
  posterior_confidence: number;
  posterior_confidence_pct: number;
  latent_posteriors: Record<string, number>;
  contributions: Record<string, number>;
  x_direct_contribution: number;
  computation_log: string[];
}

export interface LatentReasoningArtifact {
  query_summary: string;
  max_latent_variables: number;
  observed_input: LatentNode | null;
  latent_nodes: LatentNode[];
  output_node: LatentNode | null;
  confidence_node: LatentNode | null;
  edges: LatentEdge[];
  summary: string;
  uncertainty_notes: string[];
  confidence_driver_summary: string;
  bayesian_result: BayesianResult | null;
}

export interface Message {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  confidence?: ConfidenceScore;
  sources: Source[];
  tool_events: ToolEvent[];
  reasoning_summary?: ReasoningSummary;
  latent_reasoning?: LatentReasoningArtifact;
  response_mode: string;
  hazard_type: string;
}

export interface ChatSummary {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatDetail {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
  messages: Message[];
}

export interface ActivityStep {
  step: string;
  label: string;
  status: 'pending' | 'active' | 'done';
}

export interface SSEEvent {
  type: string;
  [key: string]: unknown;
}
