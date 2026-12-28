"""Illustrative sketch of the analyst scoring. Not the production code.

score = relevance (0-45) + urgency (0-20) + diversity (0-25) + penalty (-20..0)
"""
from dataclasses import dataclass
from datetime import date

PUBLISH_NOW = 70
IDEA_BANK = 40

UNDER_COVERED = {"hotel", "car_rental", "cruise", "international", "fintech"}
MID_COVERAGE = {"mid_bank"}


@dataclass
class Offer:
    category: str
    program_group: str          # e.g. "hotel", "international", "major_airline"
    bonus_percent: int | None
    valid_until: date | None
    confirmed_on_official_site: bool


def relevance(o: Offer) -> int:
    if o.bonus_percent is None:
        return 10
    if o.bonus_percent >= 80:
        return 40 if o.category == "transfer_bonus" else 35
    if o.bonus_percent >= 50:
        return 27
    return 12


def urgency(o: Offer, today: date) -> int:
    if o.valid_until is None:
        return 5
    days = (o.valid_until - today).days
    if days < 0:
        return 0
    return 20 if days == 0 else 15 if days == 1 else 10 if days <= 7 else 5


def diversity(o: Offer) -> int:
    if o.program_group in UNDER_COVERED:
        return 22
    if o.program_group in MID_COVERAGE:
        return 12
    return 3                    # the programs everyone already covers


def penalty(o: Offer) -> int:
    return 0 if o.confirmed_on_official_site else -10


def score(o: Offer, today: date) -> tuple[int, str]:
    if o.valid_until and o.valid_until < today:
        return 0, "discarded"
    total = max(0, min(100, relevance(o) + urgency(o, today) + diversity(o) + penalty(o)))
    if not o.confirmed_on_official_site:
        return total, "discarded"   # golden rule: no official confirmation, no post
    if total >= PUBLISH_NOW:
        return total, "publish_now"
    if total >= IDEA_BANK:
        return total, "idea_bank"
    return total, "discarded"


if __name__ == "__main__":
    today = date(2026, 12, 28)
    hotel = Offer("hotels_and_car_rental", "hotel", 100, date(2026, 12, 29), True)
    common = Offer("points_purchase", "major_airline", 40, None, True)
    print(score(hotel, today))   # (72, 'publish_now')
    print(score(common, today))  # (20, 'discarded')
