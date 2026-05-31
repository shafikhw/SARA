# SARA — Latent Reasoning & Bayesian Confidence
## Technical Report

---

## 1. Overview

SARA uses a **latent-guided reasoning pipeline** that runs before final response generation. For every user query, the system:

1. Aggregates all available evidence into a single observed node **X**
2. Discovers a set of disaster-specific **latent variables** Z₁, Z₂, …, Zₙ
3. Constructs a **directed dependency graph** with edges X→Zᵢ, X→Y, Zᵢ→Y, and Zᵢ→Zⱼ
4. Runs a **calibrated Bayesian inference engine** to compute the posterior confidence P(Y | Z, X)
5. Feeds the resulting latent structure and confidence into the final response generation

The confidence score produced by this pipeline is the **single source of truth** — it is displayed in the response text, the latent reasoning panel, and the confidence badge.

---

## 2. Graph Structure

The latent reasoning graph is a directed acyclic graph (DAG) with four node types and four edge types.

### 2.1 Node Types

| Node Type | Symbol | Description |
|-----------|--------|-------------|
| `observed_input` | **X** | Single aggregated evidence node containing all observed data |
| `latent` | **Zᵢ** | Discovered latent variable (hidden factor affecting response quality) |
| `output` | **Y** | The final response node |
| `confidence_driver` | **P(Y)** | Response confidence meta-node |

### 2.2 Edge Types

| Edge | Cardinality | Semantics |
|------|------------|-----------|
| X → Zᵢ | Required for every Zᵢ | How observed evidence informs each latent variable |
| X → Y | Exactly one | Direct influence of evidence on the response |
| Zᵢ → Y | Required for every Zᵢ | How each latent variable affects response quality |
| Zᵢ → Zⱼ | Optional, where causally meaningful | Inter-latent dependencies |

Each edge carries an `influence_level` ∈ {`low`, `medium`, `high`}, which maps to a numeric weight:

```
w(high)   = 0.85
w(medium) = 0.55
w(low)    = 0.25
```

### 2.3 Graph Completeness Enforcement

After the LLM produces the latent graph, a post-processing step (`_ensure_complete_graph`) guarantees structural completeness:

- If any Zᵢ is missing an X → Zᵢ edge, one is added with `influence_level = "medium"`
- If any Zᵢ is missing a Zᵢ → Y edge, one is added with `influence_level = "medium"`
- If no X → Y edge exists, one is added with `influence_level = "medium"`

This ensures **no latent node is ever isolated** in the graph.

---

## 3. Evidence Aggregation (X Node)

All observed evidence is aggregated into a single `LatentNode` with `id = "x_evidence"`. The components include:

| Component | Source |
|-----------|--------|
| User query | Direct user input (truncated to 150 chars in X description) |
| User location | `get_user_location` tool output or default ("Beirut, Lebanon") |
| Current time | `get_current_time` tool output or system UTC time |
| Hazard classification | `classify_incident` tool output |
| Response mode | `select_response_mode` tool output |
| Tool outputs | All tool call results (up to 300 chars each) |
| Web search results | Up to 8 sources with titles and snippets |
| Chat context | Last 6 messages from session memory |

The aggregated description is formatted as:

```
Aggregated evidence: User query: "..."; Location: Beirut, Lebanon; 
Time: 2026-05-20T12:30:00; Hazard: earthquake; Mode: emergency; 
3 tool outputs; 6 web sources; 4 prior messages
```

---

## 4. Latent Variable Discovery

### 4.1 LLM Call

The latent discovery step uses **GPT-4o-mini** with `temperature = 0.4` to discover up to `max_latent_variables` (default: 4, range: 1–8) latent factors. The model receives the full evidence bundle and is prompted to output a JSON structure containing:

- `latent_nodes[]` — each with `id`, `name`, `description`, `relevance_score`, `node_type`
- `edges[]` — each with `source`, `target`, `explanation`, `influence_level`
- `output_node`, `confidence_node` — fixed structural nodes
- `summary`, `uncertainty_notes[]`, `confidence_driver_summary`

### 4.2 Calibration Guidance in Prompt

The prompt instructs the LLM to assign calibrated `relevance_score` values representing P(Zᵢ = favorable | X):

| Evidence Quality | Target Score Range |
|-----------------|-------------------|
| Strong, confirmed, multi-source | 0.9+ |
| Moderate, partially supported | 0.6–0.8 |
| Uncertain, unconfirmed, sparse | 0.3–0.5 |
| Weak, contradicted, absent | Below 0.3 |

### 4.3 Inter-Latent Dependency Examples

The prompt provides explicit examples of causally grounded Zᵢ → Zⱼ dependencies:

| Edge | Rationale |
|------|-----------|
| z_source_agreement → z_official_confirmation | Source consensus increases likelihood of official verification |
| z_official_confirmation → z_misinformation_risk | Official confirmation reduces misinformation risk |
| z_infrastructure_status → z_shelter_accessibility | Infrastructure damage affects shelter access |
| z_hazard_severity → z_urgency_level | Severe hazards increase urgency |
| z_hazard_severity → z_infrastructure_status | Severe hazards damage infrastructure |
| z_source_agreement → z_misinformation_risk | Source agreement reduces misinformation risk |

### 4.4 Chain-of-Thought Streaming

During latent discovery, raw reasoning tokens are streamed to the frontend as `latent_cot` events. These are displayed temporarily as the model reasons, then hidden once the structured artifact is emitted and response generation begins.

---

## 5. Bayesian Inference Pipeline

The inference engine (`compute_bayesian_confidence`) takes the completed `LatentReasoningArtifact` and computes a calibrated posterior P(Y | Z, X) through seven sequential steps.

### 5.1 Step 1 — Prior Initialization with Shrinkage

Each latent variable's `relevance_score` (assigned by the LLM) is treated as a raw prior. A **shrinkage transformation** pulls extreme values toward 0.5 to prevent the LLM from trivially inflating scores:

$$
P_0(Z_i | X) = 0.5 + \alpha \cdot (r_i - 0.5)
$$

where:
- $r_i$ = `clamp(relevance_score, 0.05, 0.95)`
- $\alpha$ = 0.85 (shrinkage factor)

The result is clamped to [0.08, 0.93].

**Effect**: A raw score of 0.90 becomes `0.5 + 0.85 × 0.40 = 0.84`. A raw score of 0.30 becomes `0.5 + 0.85 × (−0.20) = 0.33`.

### 5.2 Step 2 — Inter-Latent Belief Propagation (Zᵢ → Zⱼ)

For each Zᵢ → Zⱼ edge, the target posterior is updated based on the source posterior. The update is run for **2 passes** over all Z→Z edges:

$$
\Delta_{ij} = (P(Z_i | X) - 0.5) \cdot w_{ij} \cdot \lambda
$$

$$
P(Z_j | X) \leftarrow \text{clamp}(P(Z_j | X) + \Delta_{ij},\ 0.08,\ 0.93)
$$

where:
- $w_{ij}$ = `INFLUENCE_WEIGHT[edge.influence_level]`
- $\lambda$ = 0.35 (propagation strength)

**Interpretation**: If the source variable is in a favorable state (P > 0.5), it pushes the target variable upward. If it is in an unfavorable state (P < 0.5), it pushes the target downward. The influence is proportional to the edge weight and scaled by λ = 0.35 to prevent runaway amplification.

### 5.3 Step 3 — Weighted Evidence Strength

The evidence strength E is the **weighted average** of all Zᵢ→Y contributions:

$$
E = \frac{\sum_{i} P(Z_i | X) \cdot w_{i \to Y}}{\sum_{i} w_{i \to Y}}
$$

where $w_{i \to Y}$ = `INFLUENCE_WEIGHT[edge.influence_level]` for the Zᵢ→Y edge.

The X→Y direct contribution $d$ is extracted from the X→Y edge weight (default: 0.35).

> [!NOTE]
> An earlier version of this engine used a **Noisy-OR** model: $P(Y) = 1 - (1 - d) \cdot \prod_i (1 - P(Z_i) \cdot w_i)$. This was replaced because Noisy-OR saturates quickly with multiple factors — with 4 latent variables at moderate posteriors, confidence would routinely exceed 99%. The weighted-average approach produces more calibrated outputs.

### 5.4 Step 4 — Evidence Quality Bonuses

Bonuses reward strong positive signals. Each bonus is conditional on a specific latent variable having a posterior **above a threshold**:

| Condition | Threshold | Bonus Formula | Max Bonus |
|-----------|-----------|---------------|-----------|
| Official confirmation strong | P ≥ 0.65 | $0.04 \times \frac{P - 0.5}{0.5}$ | +0.036 |
| Source agreement strong | P ≥ 0.65 | $0.04 \times \frac{P - 0.5}{0.5}$ | +0.036 |
| Geographic relevance high | P ≥ 0.70 | $0.03 \times \frac{P - 0.5}{0.5}$ | +0.026 |
| Low misinformation risk | P ≥ 0.65 | $0.03 \times \frac{P - 0.5}{0.5}$ | +0.026 |
| Rich evidence (≥5 web sources) | count ≥ 5 | +0.04 flat | +0.040 |
| Moderate evidence (≥3 web sources) | count ≥ 3 | +0.02 flat | +0.020 |

Bonuses are detected by matching latent variable IDs (e.g., a node ID containing `"official"` or `"confirmation"` triggers the official confirmation bonus).

### 5.5 Step 5 — Uncertainty Penalties

Penalties apply only when evidence is **genuinely weak** (below stricter thresholds):

| Condition | Threshold | Penalty Formula | Max Penalty |
|-----------|-----------|-----------------|-------------|
| Weak official confirmation | P < 0.40 | $0.04 \times \frac{0.40 - P}{0.40}$ | −0.040 |
| Misinformation concern | P < 0.40 | $0.04 \times \frac{0.40 - P}{0.40}$ | −0.040 |
| Source disagreement | P < 0.40 | $0.03 \times \frac{0.40 - P}{0.40}$ | −0.030 |
| Weak geographic match | P < 0.35 | $0.03 \times \frac{0.35 - P}{0.35}$ | −0.030 |
| No web sources retrieved | X description check | −0.06 flat | −0.060 |
| Many uncertainty notes (≥4) | count ≥ 4 | −0.02 flat | −0.020 |

> [!IMPORTANT]
> Bonuses trigger at thresholds ≥0.65–0.70 while penalties trigger at thresholds <0.35–0.40. This creates a **neutral zone** (0.40–0.65) where neither bonuses nor penalties apply, preventing over-correction for moderate evidence.

### 5.6 Step 6 — Prior-Anchored Combination

The base score, bonuses, and penalties are combined and anchored to a weak prior:

$$
\text{base} = E \cdot 0.70 + d \cdot 0.30
$$

$$
\text{adjusted} = \text{base} + \text{bonus} - \text{penalty}
$$

$$
\text{raw} = \text{adjusted} \cdot (1 - \pi) + \mu \cdot \pi
$$

where:
- $\pi$ = 0.12 (prior weight — low so evidence dominates)
- $\mu$ = 0.55 (prior mean — slightly above neutral)
- $E$ = evidence strength (Step 3)
- $d$ = X→Y direct contribution

### 5.7 Step 7 — Calibrated Mapping

The raw posterior is mapped to a display-ready confidence through a **piecewise-linear interpolation** function:

| Raw Input Range | Output Confidence Range | Evidence Quality |
|-----------------|------------------------|-----------------|
| 0.00 – 0.30 | 12% – 40% | Weak, stale, conflicting |
| 0.30 – 0.50 | 40% – 60% | Mixed or limited |
| 0.50 – 0.70 | 60% – 78% | Decent, partially supported |
| 0.70 – 0.85 | 78% – 88% | Strong, multi-source |
| 0.85 – 1.00 | 88% – 95% | Very strong, officially confirmed |

Formally, for breakpoints $(x_k, y_k)$:

$$
f(\text{raw}) = y_k + \frac{\text{raw} - x_k}{x_{k+1} - x_k} \cdot (y_{k+1} - y_k) \quad \text{where } x_k \leq \text{raw} \leq x_{k+1}
$$

The final confidence is clamped to [12%, 95%].

### 5.8 Marginal Contributions

For each Zᵢ connected to Y, a **leave-one-out marginal contribution** is computed:

$$
\Delta_i = (E - E_{-i}) \cdot 0.70
$$

where $E_{-i}$ is the evidence strength recomputed with Zᵢ removed from the weighted average:

$$
E_{-i} = \frac{\sum_{j \neq i} P(Z_j | X) \cdot w_{j \to Y}}{\sum_{j \neq i} w_{j \to Y}}
$$

If Zᵢ is the only variable, $E_{-i}$ defaults to 0.5. This quantifies how much each latent variable contributes positively or negatively to the overall confidence.

---

## 6. Worked Examples

### 6.1 Example A — Strong Evidence (Earthquake Preparedness)

**Query**: *"What should I prepare at home before an earthquake?"*

**Observed Evidence (X)**: Location: Beirut, Lebanon; 6 web sources; hazard: earthquake.

**Discovered Latent Variables**:

| Variable | ID | Raw Score | After Shrinkage |
|----------|----|-----------|----------------|
| Source Agreement | z_source_agreement | 0.85 | 0.80 |
| Geographic Relevance | z_geographic_relevance | 0.90 | 0.84 |
| Official Confirmation | z_official_confirmation | 0.75 | 0.71 |

**Z→Z Edges** (1 edge): z_source_agreement → z_official_confirmation (`medium`, w=0.55)

**Step 2 — Propagation** (2 passes):
```
Pass 1:
  Δ = (0.80 - 0.50) × 0.55 × 0.35 = 0.058
  P(z_official_confirmation) = clamp(0.71 + 0.058, 0.08, 0.93) = 0.768

Pass 2:
  Δ = (0.80 - 0.50) × 0.55 × 0.35 = 0.058
  P(z_official_confirmation) = clamp(0.768 + 0.058, 0.08, 0.93) = 0.826
```

**Step 3 — Evidence Strength** (all Zi→Y edges are `high`, w=0.85):
```
E = (0.80 × 0.85 + 0.84 × 0.85 + 0.826 × 0.85) / (0.85 + 0.85 + 0.85)
  = (0.680 + 0.714 + 0.702) / 2.55
  = 2.096 / 2.55
  = 0.822
```

X→Y edge: `high` → d = 0.85

**Step 4 — Bonuses**:
```
Source agreement (P=0.80 ≥ 0.65):  0.04 × (0.80 - 0.50)/0.50 = +0.024
Geographic (P=0.84 ≥ 0.70):       0.03 × (0.84 - 0.50)/0.50 = +0.020
Official (P=0.826 ≥ 0.65):        0.04 × (0.826 - 0.50)/0.50 = +0.026
Rich evidence (6 ≥ 5 sources):    +0.040
                                   ──────
                            Total: +0.110
```

**Step 5 — Penalties**: None (all posteriors > 0.40, sources present).

**Step 6 — Combination**:
```
base     = 0.822 × 0.70 + 0.85 × 0.30 = 0.575 + 0.255 = 0.830
adjusted = 0.830 + 0.110 - 0 = 0.940
raw      = 0.940 × 0.88 + 0.55 × 0.12 = 0.827 + 0.066 = 0.893
```

**Step 7 — Calibrated Mapping**: raw = 0.893 falls in [0.85, 1.00] → output range [88%, 95%]:
```
t = (0.893 - 0.85) / (1.00 - 0.85) = 0.043 / 0.15 = 0.287
confidence = 0.88 + 0.287 × (0.95 - 0.88) = 0.88 + 0.020 = 0.900
```

$$\boxed{P(Y | Z, X) = 90\%}$$

---

### 6.2 Example B — Moderate Evidence (Flood Situation)

**Query**: *"What is the current flood situation in Beirut?"*

**Observed Evidence (X)**: Location: Beirut; 3 web sources; hazard: flood.

**Discovered Latent Variables**:

| Variable | ID | Raw Score | After Shrinkage |
|----------|----|-----------|----------------|
| Source Agreement | z_source_agreement | 0.60 | 0.585 |
| Hazard Severity | z_hazard_severity | 0.65 | 0.628 |
| Geographic Relevance | z_geographic_relevance | 0.70 | 0.670 |

**No Z→Z edges.**

**Step 3 — Evidence Strength** (edges: source→Y `medium` w=0.55, hazard→Y `high` w=0.85, geo→Y `medium` w=0.55):
```
E = (0.585 × 0.55 + 0.628 × 0.85 + 0.670 × 0.55) / (0.55 + 0.85 + 0.55)
  = (0.322 + 0.534 + 0.369) / 1.95
  = 1.225 / 1.95
  = 0.628
```

X→Y edge: `medium` → d = 0.55

**Step 4 — Bonuses**:
```
Geographic (P=0.670 ≥ 0.70):  0.03 × (0.670 - 0.50)/0.50 = +0.010
Moderate evidence (3 sources): +0.020
                                ──────
                         Total: +0.030
```

> [!NOTE]
> Source agreement (P=0.585) and hazard severity (P=0.628) are below the bonus threshold of 0.65, so they receive no bonus. They are also above the penalty threshold of 0.40, so they receive no penalty either — they fall in the neutral zone.

**Step 5 — Penalties**: None.

**Step 6 — Combination**:
```
base     = 0.628 × 0.70 + 0.55 × 0.30 = 0.440 + 0.165 = 0.605
adjusted = 0.605 + 0.030 - 0 = 0.635
raw      = 0.635 × 0.88 + 0.55 × 0.12 = 0.559 + 0.066 = 0.625
```

**Step 7 — Calibrated Mapping**: raw = 0.625 falls in [0.50, 0.70] → output range [60%, 78%]:
```
t = (0.625 - 0.50) / (0.70 - 0.50) = 0.125 / 0.20 = 0.625
confidence = 0.60 + 0.625 × (0.78 - 0.60) = 0.60 + 0.113 = 0.713
```

$$\boxed{P(Y | Z, X) = 71\%}$$

---

### 6.3 Example C — Weak Evidence (Unverified Chemical Contamination)

**Query**: *"Is there chemical contamination in my area?"*

**Observed Evidence (X)**: Location: Beirut; **0 web sources**; no confirmed hazard.

**Discovered Latent Variables**:

| Variable | ID | Raw Score | After Shrinkage |
|----------|----|-----------|----------------|
| Source Agreement | z_source_agreement | 0.30 | 0.330 |
| Official Confirmation | z_official_confirmation | 0.20 | 0.245 |
| Misinformation Risk | z_misinformation_risk | 0.35 | 0.373 |

**Z→Z Edges** (1 edge): z_source_agreement → z_official_confirmation (`medium`, w=0.55)

**Step 2 — Propagation**:
```
Pass 1:
  Δ = (0.330 - 0.50) × 0.55 × 0.35 = -0.033
  P(z_official_confirmation) = clamp(0.245 + (-0.033), 0.08, 0.93) = 0.212

Pass 2:
  Δ = (0.330 - 0.50) × 0.55 × 0.35 = -0.033
  P(z_official_confirmation) = clamp(0.212 + (-0.033), 0.08, 0.93) = 0.179
```

> [!WARNING]
> Notice how Z→Z propagation works **bidirectionally in effect**: when source agreement is low, it *lowers* official confirmation further, reflecting the logical dependency that disagreeing sources make official verification even less likely.

**Step 3 — Evidence Strength** (source→Y `medium` w=0.55, official→Y `high` w=0.85, misinfo→Y `medium` w=0.55):
```
E = (0.330 × 0.55 + 0.179 × 0.85 + 0.373 × 0.55) / (0.55 + 0.85 + 0.55)
  = (0.182 + 0.152 + 0.205) / 1.95
  = 0.539 / 1.95
  = 0.276
```

X→Y edge: `low` → d = 0.25

**Step 4 — Bonuses**: None (all posteriors < 0.65).

**Step 5 — Penalties**:
```
Source disagreement (P=0.330 < 0.40):       0.03 × (0.40 - 0.330)/0.40 = −0.005
Weak official confirmation (P=0.179 < 0.40): 0.04 × (0.40 - 0.179)/0.40 = −0.022
Misinformation concern (P=0.373 < 0.40):    0.04 × (0.40 - 0.373)/0.40 = −0.003
No web sources:                              −0.060
                                              ──────
                                       Total: −0.090
```

**Step 6 — Combination**:
```
base     = 0.276 × 0.70 + 0.25 × 0.30 = 0.193 + 0.075 = 0.268
adjusted = 0.268 + 0 - 0.090 = 0.178
raw      = 0.178 × 0.88 + 0.55 × 0.12 = 0.157 + 0.066 = 0.223
```

**Step 7 — Calibrated Mapping**: raw = 0.223 falls in [0.00, 0.30] → output range [12%, 40%]:
```
t = (0.223 - 0.00) / (0.30 - 0.00) = 0.223 / 0.30 = 0.743
confidence = 0.12 + 0.743 × (0.40 - 0.12) = 0.12 + 0.208 = 0.328
```

$$\boxed{P(Y | Z, X) = 33\%}$$

---

## 7. Summary of Results

| Scenario | Evidence Quality | Latent Posteriors | Bonuses | Penalties | Final Confidence |
|----------|-----------------|-------------------|---------|-----------|-----------------|
| Earthquake preparedness | 6 sources, official, high agreement | 0.80–0.83 | +0.110 | 0 | **90%** |
| Flood situation | 3 sources, mixed signals | 0.59–0.67 | +0.030 | 0 | **71%** |
| Chemical contamination | 0 sources, unconfirmed, misinfo risk | 0.18–0.37 | 0 | −0.090 | **33%** |

---

## 8. Design Decisions

### Why weighted average instead of Noisy-OR?

The Noisy-OR model computes $P(Y) = 1 - (1-d) \cdot \prod_i(1 - P(Z_i) \cdot w_i)$. With 4 latent variables at moderate posteriors (~0.65) and moderate weights (~0.55), the product of failure probabilities becomes very small, yielding confidence above 97%. This saturation problem makes Noisy-OR unsuitable for a system that needs to distinguish between "decent evidence" and "very strong evidence."

### Why shrinkage on priors?

The LLM assigns relevance scores as part of its latent discovery output. Without shrinkage, the model tends to assign scores in the 0.75–0.95 range for most variables, which inflates downstream confidence. A shrinkage factor of α = 0.85 provides a mild correction without collapsing the variance.

### Why separate bonuses and penalties?

A pure penalty model (the previous design) was **underconfident** — simple, well-supported queries scored in the 50s because penalties were applied broadly but positive signals were not rewarded. The dual bonus/penalty system with a neutral zone (0.40–0.65) where neither fires ensures that only genuinely strong or weak signals affect the score.

### Why piecewise-linear mapping?

A linear mapping from raw posterior to display confidence would produce unrealistic ranges. The piecewise approach allocates more resolution to the middle bands (60–78% for decent evidence) and compresses the extremes, matching human calibration expectations for confidence reporting.

### Why 2-pass propagation?

A single pass over Z→Z edges would only propagate first-order effects. Two passes allow second-order effects (e.g., A→B→C influences to partially propagate), while keeping computational cost trivial. More passes risk amplification instability without yielding meaningful additional accuracy.
