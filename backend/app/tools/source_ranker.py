"""Source ranker tool — ranks search results by credibility and relevance."""

from app.tools.registry import register_tool


# Domain credibility tiers
OFFICIAL_DOMAINS = {
    # Lebanese government
    "gov.lb", "army.gov.lb", "pcm.gov.lb", "moph.gov.lb",
    "lra.gov.lb", "finance.gov.lb", "interior.gov.lb",
    "nna-leb.gov.lb",  # National News Agency Lebanon
    # Israeli government/military (for conflict coverage)
    "gov.il", "idf.il", "mfa.gov.il",
    # International organizations
    "un.org", "who.int", "unicef.org", "icrc.org",
    "redcross.org", "reliefweb.int", "ocha.org", "fema.gov",
    "usgs.gov", "weather.gov", "emsc-csem.org",
}

HUMANITARIAN_DOMAINS = {
    "msf.org", "oxfam.org", "unhcr.org", "wfp.org",
    "savethechildren.org", "care.org", "acted.org",
    "nrc.no", "mercy.org",
    # Lebanese humanitarian
    "redcross.org.lb", "localiban.org",
    "lcrp.org",  # Lebanon Crisis Response Plan
}

MAJOR_NEWS_DOMAINS = {
    # International
    "reuters.com", "apnews.com", "bbc.com", "bbc.co.uk",
    "aljazeera.com", "france24.com", "cnn.com",
    "theguardian.com", "nytimes.com", "washingtonpost.com",
    # Lebanese news
    "lbcgroup.tv", "mtv.com.lb", "lorientlejour.com",
    "dailystar.com.lb", "naharnet.com", "annahar.com",
    "almanar.com.lb", "aljadeed.tv", "otv.com.lb",
    "megaphone.news", "the961.com", "beirut.com",
    "elnashra.com", "lebaneseexaminer.com",
    # Israeli news (important for conflict context)
    "timesofisrael.com", "haaretz.com", "ynetnews.com",
    "jpost.com", "i24news.tv", "israelhayom.com",
}


def _get_credibility(domain: str) -> tuple[str, int]:
    """Determine credibility tier and score for a domain."""
    domain_lower = domain.lower().strip()

    # Check exact and suffix matches
    for d in OFFICIAL_DOMAINS:
        if domain_lower == d or domain_lower.endswith("." + d):
            return "official", 100

    for d in HUMANITARIAN_DOMAINS:
        if domain_lower == d or domain_lower.endswith("." + d):
            return "humanitarian", 90

    for d in MAJOR_NEWS_DOMAINS:
        if domain_lower == d or domain_lower.endswith("." + d):
            return "news_major", 75

    # General heuristics
    if ".gov" in domain_lower or ".mil" in domain_lower:
        return "official", 95
    if ".gov.lb" in domain_lower or ".gov.il" in domain_lower:
        return "official", 95
    if ".org" in domain_lower or ".int" in domain_lower:
        return "organization", 70
    if ".edu" in domain_lower or ".ac." in domain_lower:
        return "academic", 65
    # Lebanese domain (.lb)
    if domain_lower.endswith(".lb") or ".com.lb" in domain_lower:
        return "news_local", 60

    # Social media gets lowest tier
    social = ["twitter.com", "x.com", "facebook.com", "tiktok.com", "instagram.com", "reddit.com"]
    for s in social:
        if s in domain_lower:
            return "social_media", 30

    return "news_other", 50


async def _rank_sources(sources: list[dict]) -> dict:
    """Rank and annotate search results by source credibility."""
    ranked = []
    for source in sources:
        domain = source.get("source", source.get("url", "").split("/")[2] if "://" in source.get("url", "") else "")
        credibility, score = _get_credibility(domain)
        ranked.append({
            **source,
            "credibility": credibility,
            "credibility_score": score,
            "domain": domain,
        })

    # Sort by credibility score descending
    ranked.sort(key=lambda x: x["credibility_score"], reverse=True)

    return {
        "ranked_sources": ranked,
        "source_count": len(ranked),
        "official_count": sum(1 for r in ranked if r["credibility"] in ("official", "humanitarian")),
        "credibility_summary": _credibility_summary(ranked),
    }


def _credibility_summary(ranked: list[dict]) -> str:
    """Generate a human-readable summary of source quality."""
    official = sum(1 for r in ranked if r["credibility"] == "official")
    humanitarian = sum(1 for r in ranked if r["credibility"] == "humanitarian")
    major_news = sum(1 for r in ranked if r["credibility"] == "news_major")
    local_news = sum(1 for r in ranked if r["credibility"] == "news_local")
    social = sum(1 for r in ranked if r["credibility"] == "social_media")

    parts = []
    if official:
        parts.append(f"{official} official government/agency")
    if humanitarian:
        parts.append(f"{humanitarian} humanitarian organization")
    if major_news:
        parts.append(f"{major_news} major news outlet")
    if local_news:
        parts.append(f"{local_news} local Lebanese news")
    if social:
        parts.append(f"{social} social media (lower reliability)")

    if not parts:
        return "No sources available to assess."
    return "Sources include: " + ", ".join(parts) + "."


def register():
    register_tool(
        name="rank_sources",
        description=(
            "Rank and filter search results by source credibility. "
            "Prioritizes official government sources (Lebanese gov.lb, Israeli gov.il), "
            "then humanitarian organizations (UNHCR, ICRC, MSF), "
            "then major news outlets (Reuters, BBC, Al Jazeera), "
            "then local Lebanese news (LBC, MTV, L'Orient Le Jour, NNA). "
            "For Lebanese-Israeli conflict queries, also ranks Israeli news sources "
            "(Times of Israel, Haaretz, Jerusalem Post, i24NEWS). "
            "Annotates each source with a credibility tier and score."
        ),
        parameters={
            "type": "object",
            "properties": {
                "sources": {
                    "type": "array",
                    "description": "List of search result objects to rank.",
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
            "required": ["sources"],
        },
        handler=_rank_sources,
    )
