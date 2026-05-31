"""Rumor check tool — verifies claims against web search results."""

from app.tools.registry import register_tool


async def _check_rumor(claim: str, search_results: list[dict] | None = None) -> dict:
    """Check a claim/rumor against available search results."""

    # If no search results provided, indicate that search is needed first
    if not search_results or len(search_results) == 0:
        return {
            "claim": claim,
            "verdict": "uncertain",
            "reason": "No search results available to verify this claim. A web search should be performed first.",
            "supporting_sources": [],
            "contradicting_sources": [],
            "recommendation": "Search for recent information about this claim before drawing conclusions.",
        }

    claim_lower = claim.lower()
    supporting = []
    contradicting = []
    neutral = []

    for result in search_results:
        snippet_lower = result.get("snippet", "").lower()
        title_lower = result.get("title", "").lower()
        combined = snippet_lower + " " + title_lower

        # Simple heuristic: check for keywords from the claim in the result
        claim_words = set(claim_lower.split())
        # Remove stop words
        stop_words = {"is", "it", "the", "a", "an", "that", "this", "are", "was", "were", "true", "really", "has", "have", "been"}
        claim_words -= stop_words
        
        match_count = sum(1 for word in claim_words if word in combined)
        relevance = match_count / max(len(claim_words), 1)

        # Check for negation/contradiction signals
        contradiction_signals = ["denied", "false", "misleading", "not true", "debunked", "no evidence", "unconfirmed", "incorrect"]
        support_signals = ["confirmed", "verified", "official", "announced", "reported", "according to"]

        is_contradicting = any(s in combined for s in contradiction_signals)
        is_supporting = any(s in combined for s in support_signals)

        source_info = {
            "title": result.get("title", ""),
            "url": result.get("url", ""),
            "source": result.get("source", ""),
            "relevance": round(relevance, 2),
        }

        if relevance > 0.3:
            if is_contradicting:
                contradicting.append(source_info)
            elif is_supporting:
                supporting.append(source_info)
            else:
                neutral.append(source_info)

    # Determine verdict
    if len(supporting) > 0 and len(contradicting) == 0:
        verdict = "supported"
        reason = f"Found {len(supporting)} supporting source(s) with no contradictions."
    elif len(contradicting) > 0 and len(supporting) == 0:
        verdict = "unsupported"
        reason = f"Found {len(contradicting)} source(s) contradicting this claim."
    elif len(supporting) > 0 and len(contradicting) > 0:
        verdict = "mixed"
        reason = f"Found conflicting reports: {len(supporting)} supporting and {len(contradicting)} contradicting."
    else:
        verdict = "uncertain"
        reason = "Could not find enough relevant sources to verify or deny this claim."

    return {
        "claim": claim,
        "verdict": verdict,
        "reason": reason,
        "supporting_sources": supporting[:3],
        "contradicting_sources": contradicting[:3],
        "neutral_sources": neutral[:3],
        "recommendation": _get_recommendation(verdict),
    }


def _get_recommendation(verdict: str) -> str:
    return {
        "supported": "This claim appears to be supported by available sources, but always verify with official channels.",
        "unsupported": "This claim does not appear to be supported. Exercise caution sharing unverified information.",
        "mixed": "Reports are conflicting. Wait for official confirmation before acting on this information.",
        "uncertain": "Unable to verify this claim. Check official government and news sources for updates.",
    }.get(verdict, "Please verify with official sources.")


def register():
    register_tool(
        name="check_rumor",
        description=(
            "Verify a claim or rumor against search results. "
            "Compares the claim against provided sources and outputs a verdict: "
            "supported, unsupported, mixed, or uncertain. "
            "Should be used after web_search has gathered relevant results."
        ),
        parameters={
            "type": "object",
            "properties": {
                "claim": {
                    "type": "string",
                    "description": "The claim or rumor to verify.",
                },
                "search_results": {
                    "type": "array",
                    "description": "Search results to check against.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "url": {"type": "string"},
                            "snippet": {"type": "string"},
                            "source": {"type": "string"},
                        },
                    },
                },
            },
            "required": ["claim"],
        },
        handler=_check_rumor,
    )
