# Milha Conferida: an agentic pipeline that verifies loyalty-program deals before publishing

🇧🇷 [Leia em português](README.pt-BR.md)

**Milha Conferida** ("verified miles") is a Brazilian Instagram channel about airline miles and loyalty points. Every post is produced by a daily pipeline of AI agents that collects deals, checks each one on the program's official website, scores it, writes and designs the content, and publishes it through the official Instagram API, **only after a human approves the exact batch**.

I designed the product, the rules and the operating model, and built the system with AI coding agents (Claude Code) in December 2026. It has been running in production since the channel launched in late December 2026. This repository is a public showcase: it explains the architecture and decisions. The working code, sources and credentials live in a private repository.

---

## The problem

Miles and points content in Brazil is noisy. Blogs and social profiles repeat the same promotions, many posts are expired or missing conditions (first purchase only, club members only, payment method), and a few large programs dominate the feed while smaller ones are ignored.

The product bet: **a channel that only publishes what it confirmed on the official site that same day**, with every condition stated, and with a deliberate push toward variety.

## What the system does every day

```mermaid
flowchart LR
    A[1. Collect<br/>blog feeds + official pages] --> B[2. Verify<br/>official site, same day]
    B --> C[3. Score<br/>analyst rubric 0-100]
    C --> D[4. Create<br/>carousel, stories, X posts, video]
    D --> E{Human approval<br/>of the exact batch}
    E -- yes, hash recorded --> F[5. Publish<br/>Instagram API / X API]
    E -- no --> G[Nothing is published]
    F --> H[(History base<br/>anti-repetition)]
    H --> D
```

| Stage | Agent | What it does |
|---|---|---|
| 1. Collect | Collector | Reads RSS feeds from specialist blogs, separates real offers from news, extracts the numbers (points per real, bonus %, miles). Optional LLM extraction for posts outside the usual patterns. |
| 2. Verify | Validator + official collector | Follows each offer to an allow-listed official domain (about 60 programs), reads the page that day and checks: still active, deadline not passed, the number actually appears. Also reads a list of official campaign pages directly. A headless browser is used only for pages that need JavaScript. |
| 3. Score | Analyst | Classifies each item into one category, filters noise, computes cost per thousand points only when the text gives both price and quantity, and scores relevance, urgency and diversity. Output: one JSON object per item with the full score breakdown and a discard reason. |
| 4. Create | Writer, designer, video | Writes the carousel, stories and X posts, draws the slides (1080x1350 JPEG) and a vertical video. A final check blocks forbidden words ("profit", "guaranteed", "investment") and posts over platform limits. |
| 5. Publish | Instagram and X publishers | Publish a batch only if its approval hash matches. Dry-run by default. |

Everything runs on **GitHub Actions** on a schedule. The daily package arrives for review at a fixed time, and nothing goes out on its own.

## The scoring rubric

The rubric was written as a specification of a senior loyalty analyst and implemented as deterministic code (it can also be used as an LLM prompt).

```
score = relevance (0-45) + urgency (0-20) + anti-bias diversity (0-25) + penalty (-20 to 0)
```

| Component | How it is scored |
|---|---|
| Relevance | Transfer bonus of 80%+ or exceptional value: 35-45. Bonus of 50-79% or a good club offer: 20-34. Low bonus or restricted offer: 5-19. Spend-based campaigns have their own calibrated band. |
| Urgency | Ends today: 20. Tomorrow: 15. In 2-7 days: 10. Later or no deadline: 5. Expired: 0. |
| Diversity (anti-bias) | Hotels, car rental, cruises, international programs and smaller fintechs: about 22. Mid-coverage banks: about 12. The most covered programs: 3. |
| Penalty | Only an unofficial source: -10. Generic, very common offer: -10. |

| Editorial queue | Score | Goes to |
|---|---|---|
| `publish_now` | 70+ | Feed carousel |
| `idea_bank` | 40-69 | Stories, or fills the carousel |
| `discarded` | below 40, noise or expired | Out, with the reason logged |

On top of the score, hard limits keep the daily package useful: **8 offers per day** (5 carousel, 3 stories), **at most 2 from the same program** while alternatives exist, and the **golden rule**: no official confirmation, no post, whatever the score.

Details and an example output: [docs/scoring.md](docs/scoring.md).

## Human in the loop, enforced in code

AI writes and designs, a person decides what goes public. The approval is not a chat message the system trusts; it is a cryptographic fingerprint of the exact batch.

```mermaid
sequenceDiagram
    participant P as Pipeline
    participant H as Human reviewer
    participant Pub as Publisher
    participant IG as Instagram API
    P->>P: Build batch (images + captions)
    P->>H: Daily package + score report + hash
    H->>Pub: "Yes" to this batch
    Pub->>Pub: Record approval.json with SHA-256 of batch
    Pub->>Pub: Recompute hash, check rules
    alt hash matches, same day, rules pass
        Pub->>IG: Create containers, publish
        Pub->>Pub: Write to history base
    else anything changed
        Pub-->>H: Refuse. Nothing published.
    end
```

Rules the publisher refuses to break (there is no flag to skip them):

- No approval file, or a hash that differs from the current batch: no publish. Any change to an image or caption after the "yes" needs a new "yes".
- A batch with offers only publishes on the same day it was verified.
- A post already published never goes out again.
- Captions over 2,200 characters, more than 30 hashtags, more than 10 images or non-JPEG files: stop.
- It only publishes. It never likes, follows, comments or sends messages.

A short illustration: [examples/approval_gate.py](examples/approval_gate.py).

## Anti-repetition memory

A history base records every offer published, per network and format, with a stable key (program + partner) and its condition. The writer reads it before choosing the day's content:

- **new** on that network: preferred;
- **new condition** (different number or rule): allowed, labelled on the slide;
- **last day** of the offer: allowed once, as a reminder;
- **returning** after 7 days off that network: allowed after new ones;
- fewer than 3 new offers: no carousel that day, rather than filling it with repeats.

## Product decisions worth noting

- **Widen sources instead of loosening the rule.** When the first days produced too few verified offers, the answer was more official sources (from a handful of blogs to about 60 programs), not accepting unverified deals.
- **Respect the sites.** Programs that block automated readers are not read directly. The system never works around bot checks or login walls. Those offers enter only when another official page shows them.
- **Official APIs only.** Instagram and X are reached only through their official APIs, with long-lived tokens kept as encrypted repository secrets, never in code.
- **Every decision is logged** with date, what was decided and why, so the rules stay explainable.
- **Calibrate with data.** The first version of the rubric let too few offers through. A simulation over the day's real items showed why, and the bands were adjusted (spend-based campaigns got their own band, the idea bank starts at 40).

## Numbers from the first days

- About 60 loyalty programs with an allow-listed official domain.
- On 27 Dec 2026, one daily run checked 95 items and confirmed 29 of them on official sites.
- Up to 60 JavaScript-dependent pages read per run with a headless browser.
- Offline test suites for the analyst and both publishers (no network, no real API calls).

## Stack

Python 3 · GitHub Actions (scheduled and manual workflows) · Playwright (headless Chromium, only where needed) · openpyxl · Pillow · ffmpeg · Instagram Graph API · X API v2 (OAuth 2.0) · optional LLM extraction through the Claude API · built with Claude Code.

## What I learned

1. **Agents need a rulebook more than a prompt.** The biggest quality jump came from writing explicit rules (what counts as confirmed, what is noise, how to score), then making the code refuse anything outside them.
2. **Put the human at the one point that matters.** Reviewing a whole pipeline is slow. Approving one hashed batch per day is fast and still gives full control over what goes public.
3. **Trust comes from showing the work.** Each daily package ships with the score breakdown and the discard reasons, so a decision can be checked in seconds.
4. **Build in days, then operate.** The first version went live in about three days. Most of the value came after, from fixing what real daily runs showed: missing conditions, repeated offers, too much of one program.
5. **Deterministic where it can be, AI where it must be.** Extraction from messy text can use an LLM; verification, scoring and the publishing gate are plain code that can be tested.

---

*Showcase repository. Source code, source lists, credentials and operating data are kept private.*
