# Scoring rubric / Régua de pontuação

The analyst agent turns each verified item into one structured record. The rubric below is the published version; the production code adds calibrated bands where the original specification gave no number.

## Categories (exactly one per item)

`transfer_bonus` · `points_purchase` · `fixed_award_chart` · `cheap_award` · `status_match` · `cards_and_lounges` (includes spend-based campaigns) · `hotels_and_car_rental` · `rule_change` · `noise_discard`

## Noise filter

An item is discarded as noise when its main goal is to sell a course, mentorship or paid group without a verifiable promotion, when it is already expired, or when no program or clear rule can be identified.

## Cost per thousand points (CPM)

Computed only when the text states both the price in BRL and the number of points or miles received:

```
cpm_brl = price_brl / total_points * 1000
```

Otherwise the field is `null`. The system never estimates a price that is not written on the page.

## Score

| Component | Range | Main bands |
|---|---|---|
| Relevance | 0 to 45 | 80%+ transfer bonus or exceptional value: 35-45 · 50-79% bonus or good club offer: 20-34 · low bonus or restricted offer: 5-19 · noise or expired: 0 |
| Urgency | 0 to 20 | ends within 24 h: 20 · 25-48 h: 15 · 3-7 days: 10 · later or no deadline: 5 · expired: 0 |
| Anti-bias diversity | 0 to 25 | under-covered (hotels, car rental, cruises, international programs, smaller fintechs): 20-25 · mid-coverage: 10-15 · most-covered programs: 0-5 |
| Penalty | -20 to 0 | single unofficial source: -10 · generic, very common offer: -10 |

`score_final` is the sum, clamped to 0-100.

## Editorial queue

| Queue | Rule | Destination |
|---|---|---|
| `publish_now` | not noise, not expired, score 70+ | feed carousel |
| `idea_bank` | not noise, not expired, score 40-69 | stories, or fills the carousel |
| `discarded` | noise, expired or score below 40 | out, reason logged |

The calibrated threshold for the idea bank is 40 (the first specification said 45). A simulation over one day's real verified items showed that 45 let too few through, and the change was approved before going live.

## Output record (illustrative, values are fictitious)

```json
{
  "standard_title": "Hotel program: 100% bonus on points purchase",
  "source_url": "https://official-program.example/promo",
  "collected_on": "2026-12-28",
  "valid_until": "2026-12-29",
  "expired": false,
  "main_category": "hotels_and_car_rental",
  "programs": ["Hotel Program"],
  "ecosystem": "hotels_car_rental",
  "is_noise": false,
  "discard_reason": null,
  "bonus_percent": 100,
  "cpm_brl": null,
  "requires_club": false,
  "requires_opt_in": true,
  "confidence": "official",
  "event_fingerprint": "2026-12-29|hotels_and_car_rental|hotel program",
  "scoring": {
    "relevance": 35,
    "urgency": 15,
    "anti_bias_diversity": 22,
    "penalty": 0,
    "score_final": 72
  },
  "editorial_queue": "publish_now",
  "facts_summary": "Points purchase with 100% bonus. Valid until 29/12/2026. Requires opt-in on the official page.",
  "suggested_angle": "Quick alert for travelers: what the bonus is worth in hotel nights."
}
```

A short version of the scoring logic: [../examples/scoring_example.py](../examples/scoring_example.py).
