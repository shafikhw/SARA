# SARA — System Overview Report

**SARA: Situational Assessment & Response Agent**
*A conversational disaster support assistant for Beirut, Lebanon*

---

## What Is SARA?

SARA is an interactive chatbot designed to help people navigate disaster situations. It serves both everyday civilians and emergency authorities — before, during, and after a crisis.

When someone asks a question like *"There is shelling nearby, what do I do?"* or *"Is the airport road closed?"*, SARA searches for up-to-date information, thinks through the situation, and delivers a clear, honest answer. It is not a generic chatbot — every part of the system is built around disaster safety, regional awareness, and transparent reasoning.

---

## Who Is It For?

| Audience | How SARA Adapts |
|----------|----------------|
| **Civilians** | Simple, calm language. Leads with actionable steps. Avoids jargon. |
| **Authorities** | More structured and analytical. Includes operational context and priorities. |

SARA recognizes which disaster phase a question belongs to:

- **Before** a disaster — preparedness, risk awareness, and emergency kit planning
- **During** a disaster — immediate safety actions, real-time alerts, shelter locations
- **After** a disaster — recovery, damage assessment, aid services, rebuilding

---

## What Can You Ask?

SARA is designed to handle questions such as:

- 🌍 *"What disasters are most likely to affect my area?"*
- 📦 *"What should I prepare at home before an earthquake?"*
- 🚨 *"There is shelling nearby, what do I do right now?"*
- 🏥 *"Where is the nearest shelter or hospital?"*
- 📡 *"What is happening right now in my area?"*
- 🔍 *"Is it true that the airport road is closed?"*

It is especially strong on:

- **Location-specific safety guidance** — tailored to Beirut and Lebanon
- **Alert interpretation** — explaining what official warnings mean in practice
- **Shelter and resource lookup** — finding nearby aid, hospitals, and shelters
- **Misinformation checking** — verifying rumors and unconfirmed claims
- **Concise operational summaries** — clear overviews for decision makers

---

## How Does SARA Think?

When you send a message, SARA follows a structured three-phase pipeline rather than simply generating text. This makes its answers more grounded, more transparent, and more reliable.

### Phase 1: Gather Evidence

SARA begins by collecting all available information before writing a single word of its answer. It uses a suite of built-in tools:

| Tool | Purpose |
|------|---------|
| **Web Search** | Searches the internet for current news, alerts, and official reports. Prioritizes Lebanese and regional sources. |
| **Location Lookup** | Determines the user's location context (default: Beirut, Lebanon). |
| **Current Time** | Fetches the local date and time for time-sensitive assessments. |
| **Incident Classifier** | Categorizes the hazard type (earthquake, flood, conflict, etc.). |
| **Response Mode Selector** | Determines whether the response should be emergency-focused, informational, or recovery-oriented. |
| **Source Ranker** | Evaluates the credibility and relevance of retrieved sources. |
| **Rumor Checker** | Cross-references claims against search results to flag potential misinformation. |

All of these run automatically in the background. The user sees brief activity indicators (e.g., *"Searching the web…"*, *"Classifying incident…"*) while this happens.

### Phase 2: Latent Reasoning (Behind-the-Scenes Analysis)

This is the most distinctive part of SARA. Before writing its answer, the system performs a structured reasoning step that analyzes the *hidden factors* influencing the quality and reliability of the response.

Think of it this way: when a disaster expert answers a question, they don't just recite facts. They mentally assess questions like:

- *Do the sources agree with each other?*
- *Has this been officially confirmed?*
- *How relevant is this information to this specific location?*
- *How severe is the hazard?*
- *Is there a misinformation risk?*

SARA makes this reasoning explicit. It discovers a set of **latent variables** — hidden factors that affect how confident and reliable the answer should be. It then maps out how these factors relate to each other and to the final response.

#### What the user sees

In the chat interface, each response includes an expandable **"Latent Reasoning"** panel. Opening it reveals:

- **Observed Evidence (X)** — a summary of everything SARA knows: the user's question, their location, the current time, what the web search found, which tools ran, and any relevant chat history. All of this is bundled into a single evidence package.

- **Discovered Latent Variables (Z)** — the hidden factors SARA identified for this specific question. For example:
  - *Source Agreement* — Do multiple sources tell the same story?
  - *Official Confirmation* — Has this been verified by authorities?
  - *Geographic Relevance* — Is this information specific to the user's area?
  - *Hazard Severity* — How serious is the current threat?
  - *Misinformation Risk* — How likely is it that the available information is accurate?

- **Dependency Graph** — a visual map showing how the evidence, latent factors, and final response connect. For example, the graph might show that *source agreement* increases the likelihood of *official confirmation*, which in turn reduces *misinformation risk*. These are not arbitrary links — they represent real logical relationships.

- **Bayesian Confidence** — a mathematically computed confidence score (explained in the next section).

#### Why this matters

Most chatbots produce answers with no explanation of *why* they are or aren't confident. SARA makes its reasoning transparent. A user can open the latent panel and see: *"The sources disagree, official confirmation is missing, and the geographic match is weak — that is why the confidence is only 45%."*

### Phase 3: Generate the Final Response

Only after gathering evidence and completing the latent reasoning does SARA write its answer. The discovered latent structure is fed into the response generation step, so the final answer is informed by the reasoning analysis. This means SARA's answers are conditioned on what it discovered about the uncertainty landscape, not just on the raw question.

---

## How Does the Confidence Score Work?

Every SARA response ends with a confidence score, such as **"Confidence: 78%"**. This is not a guess — it is computed by a calibrated Bayesian inference engine that analyzes the latent variable structure.

### How the score is calculated

1. **Starting point**: Each latent variable is assigned a probability based on the evidence. For example, if multiple sources agree, the *Source Agreement* variable might be set to 75%.

2. **Inter-variable influence**: The system propagates influence between related variables. If *Source Agreement* is high, this boosts *Official Confirmation* because consistent information is more likely to be officially verified.

3. **Bonuses and penalties**: The system looks for strong positive and negative signals:
   - Strong official confirmation, high source agreement, or rich web evidence → confidence goes up
   - Missing official data, high misinformation risk, or zero web sources → confidence goes down

4. **Calibrated mapping**: The raw score is mapped to a realistic confidence band so the final percentage reflects genuine evidence quality:

| Evidence Quality | Confidence Range |
|-----------------|-----------------|
| Strong, direct, recent, multi-source support | 80–92% |
| Decent but incomplete support | 65–80% |
| Mixed or limited evidence | 50–65% |
| Weak, stale, conflicting, or heavily inferred | Below 50% |

5. **Single source of truth**: The Bayesian confidence is used everywhere — in the response text, in the latent panel, and in the confidence badge. There is no inconsistency.

### What this means for users

- A score of **85%** means SARA has strong evidence from multiple agreeing, credible sources.
- A score of **60%** means the evidence is partial — some information is missing or unconfirmed.
- A score of **35%** means SARA is operating with very limited evidence and the answer should be treated with caution.

SARA will always tell you *why* the confidence is at that level.

---

## Safety Principles

SARA follows strict safety rules that cannot be overridden:

1. **Life safety first** — in an active emergency, SARA always prioritizes protective actions.
2. **No fabrication** — SARA never invents shelters, hospitals, road conditions, or alerts. If it doesn't know, it says so.
3. **Official sources preferred** — government, humanitarian, and credible news sources take priority.
4. **Honest about uncertainty** — confirmed facts are clearly distinguished from unverified reports.
5. **Conservative under pressure** — when lives may be at risk, SARA gives cautious advice and always directs users to official emergency contacts.

Emergency numbers are included whenever the topic involves an active emergency:

| Service | Number |
|---------|--------|
| Lebanese Civil Defense | 125 |
| Lebanese Red Cross | 140 |
| Fire Department | 175 |
| General Security | 1717 |
| Internal Security | 112 |

> SARA always clarifies that it is **not an official emergency authority** and that users should follow instructions from local authorities.

---

## Technical Architecture at a Glance

For readers who want a brief sense of how the system is built:

- **Frontend**: A responsive web interface built with React and TypeScript, featuring real-time streaming, activity indicators, and the interactive latent reasoning panel.
- **Backend**: A Python server (FastAPI) that orchestrates the multi-phase pipeline, manages chat history, and coordinates with OpenAI's API.
- **AI Model**: Powered by OpenAI's GPT-4o with built-in web search and custom tool calling.
- **Reasoning Engine**: A custom Bayesian inference module that computes calibrated confidence from the discovered latent variable graph.
- **Data**: Chat history is stored locally in a lightweight SQLite database. No data is sent to third parties beyond the AI model provider.

---

## Summary

SARA is not a generic chatbot with disaster topics layered on top. It is a purpose-built system where every component — from evidence gathering to latent reasoning to confidence scoring — is designed for one goal: **helping people make better decisions in stressful, uncertain situations**.

The key idea behind SARA is **transparency under uncertainty**. Rather than hiding its reasoning behind a confident-sounding paragraph, SARA shows you exactly what evidence it found, what hidden factors it considered, how those factors relate to each other, and how confident it is in the final answer — all computed from the evidence, not just estimated by the AI.
