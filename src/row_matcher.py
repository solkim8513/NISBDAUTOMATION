from __future__ import annotations

import re
from itertools import combinations

from rapidfuzz import fuzz

from src.models import OpportunityRow, RelatedRowMatch


def find_related_rows(rows: list[OpportunityRow], minimum_score: float = 88) -> list[RelatedRowMatch]:
    matches: list[RelatedRowMatch] = []
    for row_a, row_b in combinations(rows, 2):
        score, reasons = _score_pair(row_a, row_b)
        if score >= minimum_score:
            matches.append(
                RelatedRowMatch(
                    row_a=row_a.row_number,
                    row_b=row_b.row_number,
                    item_a=row_a.item_number,
                    item_b=row_b.item_number,
                    similarity_score=round(score, 1),
                    confidence="High" if score >= 90 else "Medium",
                    reasons="; ".join(reasons),
                )
            )
    return sorted(matches, key=lambda item: item.similarity_score, reverse=True)


def _score_pair(row_a: OpportunityRow, row_b: OpportunityRow) -> tuple[float, list[str]]:
    reasons: list[str] = []
    title_score = fuzz.token_set_ratio(_clean_title(row_a.name), _clean_title(row_b.name))
    score = title_score * 0.65
    if title_score >= 80:
        reasons.append(f"title similarity {title_score:.0f}")

    source_score = fuzz.token_set_ratio(row_a.source, row_b.source)
    score += source_score * 0.15
    if source_score >= 85 and row_a.source and row_b.source:
        reasons.append("source similarity")

    if row_a.link and row_b.link:
        link_score = 100 if row_a.link == row_b.link else fuzz.partial_ratio(row_a.link, row_b.link)
        score += link_score * 0.15
        if link_score >= 90:
            reasons.append("matching or similar link")

    overlap = _keyword_overlap(row_a, row_b)
    score += min(overlap * 4, 20)
    if overlap:
        reasons.append(f"{overlap} shared opportunity keywords")

    if _progression_signal(row_a, row_b):
        score += 8
        reasons.append("watch/gate/proceed progression")

    return min(score, 100), reasons


def _clean_title(value: str) -> str:
    text = re.sub(r"\b(RFI|RFQ|RFP)\d+\b", "", value or "", flags=re.I)
    text = re.sub(r"[^a-zA-Z0-9 ]", " ", text)
    return re.sub(r"\s+", " ", text).strip().lower()


def _keyword_overlap(row_a: OpportunityRow, row_b: OpportunityRow) -> int:
    stop = {"the", "and", "for", "with", "support", "services", "rfi", "rfp", "rfq", "mras"}
    words_a = {w.lower() for w in re.findall(r"[A-Za-z0-9]{3,}", row_a.name) if w.lower() not in stop}
    words_b = {w.lower() for w in re.findall(r"[A-Za-z0-9]{3,}", row_b.name) if w.lower() not in stop}
    return len(words_a & words_b)


def _progression_signal(row_a: OpportunityRow, row_b: OpportunityRow) -> bool:
    text = f"{row_a.action_text} {row_b.action_text}".lower()
    return ("watch" in text or "continue" in text) and "gate" in text and "proceed" in text
