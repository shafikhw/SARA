"""Calibrated Bayesian inference engine for the latent reasoning graph.

Uses a balanced model with:
  - Evidence strength (upward signal from strong latent factors)
  - Evidence quality bonuses (rewarding strong positive signals)
  - Uncertainty penalties (only for genuinely weak evidence)
  - Inter-latent (Z→Z) belief propagation
  - Calibrated mapping to produce realistic confidence ranges

Target calibration bands:
  80–92%  — strong, direct, recent, multi-source support
  65–80%  — decent but incomplete support  
  50–65%  — mixed or limited evidence
  below 50% — weak, stale, conflicting, or heavily inferred
"""

from __future__ import annotations
from app.storage.models import LatentReasoningArtifact, BayesianResult

# Qualitative influence → numeric weight
INFLUENCE_WEIGHT = {"high": 0.85, "medium": 0.55, "low": 0.25}


def compute_bayesian_confidence(artifact: LatentReasoningArtifact) -> BayesianResult:
    """
    Compute a calibrated posterior confidence from the latent graph.

    Pipeline:
      1. Initialize P(Zᵢ|X) from relevance_score (light shrinkage)
      2. Propagate through Zᵢ→Zⱼ edges (2-pass belief update)
      3. Compute weighted evidence strength from Zᵢ→Y edges
      4. Compute evidence quality bonuses (reward strong signals)
      5. Compute uncertainty penalties (penalize genuine weaknesses)
      6. Combine into calibrated posterior
    """
    log: list[str] = []

    if not artifact.latent_nodes:
        return BayesianResult(
            posterior_confidence=0.5,
            posterior_confidence_pct=50,
            computation_log=["No latent variables discovered — using default 50%"],
        )

    # ── Step 1: Initialize priors P(Zᵢ|X) with light shrinkage ──
    # Mild shrinkage (0.85) prevents the model from trivially saying 0.95
    # but doesn't crush everything toward 0.5
    priors: dict[str, float] = {}
    for node in artifact.latent_nodes:
        raw = _clamp(node.relevance_score, 0.05, 0.95)
        shrunk = 0.5 + 0.85 * (raw - 0.5)
        priors[node.id] = _clamp(shrunk, 0.08, 0.93)

    log.append(f"Initialized {len(priors)} latent priors")

    # ── Step 2: Zᵢ→Zⱼ propagation (2-pass belief update) ──
    z_ids = set(priors.keys())
    zz_edges = [e for e in artifact.edges if e.source in z_ids and e.target in z_ids]

    if zz_edges:
        for _ in range(2):
            for edge in zz_edges:
                w = INFLUENCE_WEIGHT.get(edge.influence_level, 0.5)
                src_p = priors[edge.source]
                tgt_p = priors[edge.target]
                # If source is strong (>0.5), boost target; if weak (<0.5), dampen
                delta = (src_p - 0.5) * w * 0.35
                priors[edge.target] = _clamp(tgt_p + delta, 0.08, 0.93)

        log.append(f"Z→Z propagation: {len(zz_edges)} edges, 2 passes")

    # ── Step 3: Compute weighted evidence strength from Zᵢ→Y ──
    x_id = artifact.observed_input.id if artifact.observed_input else "x_evidence"
    y_ids = set()
    if artifact.output_node:
        y_ids.add(artifact.output_node.id)
    if artifact.confidence_node:
        y_ids.add(artifact.confidence_node.id)
    if not y_ids:
        y_ids = {"y_response"}

    x_direct = 0.35  # default direct evidence strength
    zi_to_y: list[tuple[str, float, float]] = []

    for edge in artifact.edges:
        if edge.target in y_ids:
            w = INFLUENCE_WEIGHT.get(edge.influence_level, 0.5)
            if edge.source == x_id:
                x_direct = w
            elif edge.source in priors:
                zi_to_y.append((edge.source, priors[edge.source], w))

    # Weighted average of latent posterior contributions
    if zi_to_y:
        weighted_sum = sum(p * w for _, p, w in zi_to_y)
        weight_total = sum(w for _, _, w in zi_to_y)
        evidence_strength = weighted_sum / weight_total
    else:
        evidence_strength = 0.5

    log.append(f"Evidence strength: {evidence_strength:.3f}")
    log.append(f"X→Y direct: {x_direct:.2f}")

    # ── Step 4: Evidence quality bonuses (reward strong signals) ──
    bonus = 0.0
    bonus_notes: list[str] = []

    for n in artifact.latent_nodes:
        nid = n.id.lower()
        p = priors[n.id]

        # Bonus for strong official confirmation
        if ("official" in nid or "confirmation" in nid) and p >= 0.65:
            b = 0.04 * (p - 0.5) / 0.5
            bonus += b
            bonus_notes.append(f"Official confirmation strong (+{b:.3f})")

        # Bonus for strong source agreement
        if "source" in nid and ("agreement" in nid or "consensus" in nid) and p >= 0.65:
            b = 0.04 * (p - 0.5) / 0.5
            bonus += b
            bonus_notes.append(f"Source agreement strong (+{b:.3f})")

        # Bonus for high geographic relevance
        if ("geographic" in nid or "geo_relevance" in nid or "location" in nid) and p >= 0.70:
            b = 0.03 * (p - 0.5) / 0.5
            bonus += b
            bonus_notes.append(f"Geographic relevance high (+{b:.3f})")

        # Bonus for low misinformation risk (high P = accurate info)
        if ("misinformation" in nid or "information_quality" in nid) and p >= 0.65:
            b = 0.03 * (p - 0.5) / 0.5
            bonus += b
            bonus_notes.append(f"Low misinformation risk (+{b:.3f})")

    # Bonus for rich evidence (many web sources)
    if artifact.observed_input:
        desc = artifact.observed_input.description.lower()
        for marker in ["web source", "web sources"]:
            if marker in desc:
                try:
                    # Extract source count from description
                    parts = desc.split(marker)[0].strip().split()
                    count_str = parts[-1] if parts else "0"
                    count = int(count_str)
                    if count >= 5:
                        b = 0.04
                        bonus += b
                        bonus_notes.append(f"Rich evidence ({count} sources, +{b:.3f})")
                    elif count >= 3:
                        b = 0.02
                        bonus += b
                        bonus_notes.append(f"Moderate evidence ({count} sources, +{b:.3f})")
                except (ValueError, IndexError):
                    pass
                break

    if bonus_notes:
        log.append(f"Quality bonuses: +{bonus:.3f}")
        for note in bonus_notes:
            log.append(f"  {note}")

    # ── Step 5: Uncertainty penalties (only for genuine weaknesses) ──
    penalty = 0.0
    penalty_notes: list[str] = []

    for n in artifact.latent_nodes:
        nid = n.id.lower()
        p = priors[n.id]

        # Penalty for weak official confirmation (only when clearly low)
        if ("official" in nid or "confirmation" in nid) and p < 0.40:
            pen = 0.04 * (0.40 - p) / 0.40
            penalty += pen
            penalty_notes.append(f"Weak official confirmation (−{pen:.3f})")

        # Penalty for high misinformation risk (low P = high risk)
        if ("misinformation" in nid or "rumor" in nid) and p < 0.40:
            pen = 0.04 * (0.40 - p) / 0.40
            penalty += pen
            penalty_notes.append(f"Misinformation concern (−{pen:.3f})")

        # Penalty for source disagreement (only when clearly low)
        if "source" in nid and ("agreement" in nid or "consensus" in nid) and p < 0.40:
            pen = 0.03 * (0.40 - p) / 0.40
            penalty += pen
            penalty_notes.append(f"Source disagreement (−{pen:.3f})")

        # Penalty for weak geographic relevance
        if ("geographic" in nid or "geo_relevance" in nid) and p < 0.35:
            pen = 0.03 * (0.35 - p) / 0.35
            penalty += pen
            penalty_notes.append(f"Weak geographic match (−{pen:.3f})")

    # Penalty for zero web sources
    if artifact.observed_input:
        desc = artifact.observed_input.description.lower()
        if "0 web sources" in desc or "no web sources" in desc:
            penalty += 0.06
            penalty_notes.append("No web sources (−0.060)")

    # Penalty for many uncertainty notes
    if len(artifact.uncertainty_notes) >= 4:
        pen = 0.02
        penalty += pen
        penalty_notes.append(f"Many uncertainties noted (−{pen:.3f})")

    if penalty_notes:
        log.append(f"Uncertainty penalties: −{penalty:.3f}")
        for note in penalty_notes:
            log.append(f"  {note}")

    # ── Step 6: Combine into calibrated posterior ──
    # Base: mix evidence strength with X→Y direct contribution
    # Weight evidence strength more heavily since it captures latent analysis
    base = evidence_strength * 0.70 + x_direct * 0.30

    # Apply bonuses and penalties
    adjusted = base + bonus - penalty

    # Light anchoring toward a moderate prior (0.55) to prevent wild swings
    # But with low weight (0.12) so evidence dominates
    prior = 0.55
    prior_weight = 0.12
    raw = adjusted * (1.0 - prior_weight) + prior * prior_weight

    log.append(f"Raw posterior: {raw:.4f} (base={base:.3f}, +{bonus:.3f}, −{penalty:.3f})")

    # Map to display range using a calibrated sigmoid-like function
    # This stretches the usable confidence range [0.2, 0.85] → [15%, 92%]
    # instead of compressing everything toward 50%
    posterior = _calibrated_map(raw)

    log.append(f"Calibrated posterior: {posterior:.4f}")

    # ── Step 7: Marginal contributions ──
    contributions: dict[str, float] = {}
    if zi_to_y:
        for z_id, p_z, w in zi_to_y:
            remaining = [(z2, p2, w2) for z2, p2, w2 in zi_to_y if z2 != z_id]
            if remaining:
                alt_strength = sum(p2 * w2 for _, p2, w2 in remaining) / sum(w2 for _, _, w2 in remaining)
            else:
                alt_strength = 0.5
            delta = (evidence_strength - alt_strength) * 0.70  # scaled by evidence weight
            contributions[z_id] = round(delta, 4)

    for node in artifact.latent_nodes:
        if node.id not in contributions:
            contributions[node.id] = 0.0

    pct = int(round(posterior * 100))
    pct = max(12, min(95, pct))

    if contributions:
        top = max(contributions.items(), key=lambda x: abs(x[1]))
        log.append(f"Top contributor: {top[0]} ({top[1]:+.4f})")

    log.append(f"Final: P(Y|Z,X) = {pct}%")

    return BayesianResult(
        posterior_confidence=round(posterior, 4),
        posterior_confidence_pct=pct,
        latent_posteriors={k: round(v, 4) for k, v in priors.items()},
        contributions=contributions,
        x_direct_contribution=round(x_direct, 4),
        computation_log=log,
    )


def _calibrated_map(raw: float) -> float:
    """
    Map a raw posterior value to a well-calibrated confidence score.
    
    Uses a piecewise linear mapping designed to produce realistic
    confidence ranges instead of compressing everything to the middle.
    
    Input range [0.0, 1.0] → Output range [0.12, 0.95]
    
    Mapping bands:
      raw < 0.30  →  12–40%  (weak evidence)
      raw 0.30–0.50 →  40–60%  (mixed evidence)
      raw 0.50–0.70 →  60–78%  (decent evidence)
      raw 0.70–0.85 →  78–88%  (strong evidence)
      raw > 0.85  →  88–95%  (very strong evidence)
    """
    raw = _clamp(raw, 0.0, 1.0)
    
    # Piecewise linear interpolation
    breakpoints = [
        (0.00, 0.12),
        (0.30, 0.40),
        (0.50, 0.60),
        (0.70, 0.78),
        (0.85, 0.88),
        (1.00, 0.95),
    ]
    
    for i in range(len(breakpoints) - 1):
        x0, y0 = breakpoints[i]
        x1, y1 = breakpoints[i + 1]
        if raw <= x1:
            t = (raw - x0) / (x1 - x0) if x1 > x0 else 0
            return y0 + t * (y1 - y0)
    
    return breakpoints[-1][1]


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))
