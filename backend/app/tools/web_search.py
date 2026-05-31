"""Web search tool description — search is handled natively by OpenAI's Responses API."""

# NOTE: The actual web search is performed by OpenAI's built-in web_search tool
# configured in openai_client.py. This file is kept as a reference for the
# web search description and is NOT registered as a custom function tool.

WEB_SEARCH_DESCRIPTION = (
    "Search the web for current disaster-related information, alerts, "
    "official sources, shelters, hospitals, road closures, aid availability, "
    "weather alerts, and other relevant up-to-date facts. "
    "Sources to prioritize: "
    "Lebanese news websites (LBC, MTV Lebanon, L'Orient Le Jour, Daily Star Lebanon, Naharnet, NNA), "
    "Lebanese government websites (gov.lb, army.gov.lb, pcm.gov.lb, moph.gov.lb), "
    "Lebanese platforms (Lebanese Red Cross, Lebanese Civil Defense), "
    "UN and humanitarian organizations (UNHCR, UNICEF, OCHA, ICRC, ReliefWeb), "
    "major international news outlets (Reuters, AP, BBC, Al Jazeera, France24). "
    "For queries about the Lebanese-Israeli conflict, also include: "
    "Israeli news websites (Times of Israel, Haaretz, Ynet, Jerusalem Post, i24NEWS), "
    "official Israeli statements and military communications (IDF spokesperson), "
    "and cross-reference claims from both sides for balanced verification. "
    "Strongly prefer authoritative and official sources when possible."
)
