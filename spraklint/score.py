"""Fault score and Poisson log-likelihood leaning calculation."""
from __future__ import annotations

import math
from typing import Dict, Mapping, Sequence, Tuple

from .rules import Rule


def compute_leaning(
    active_rules: Sequence[Rule],
    hit_counts: Mapping[str, int],
    words: int,
    fitted: Mapping[str, dict],
    leanings: Sequence[str] = (),
) -> Dict[str, float]:
    """Compute Poisson log-likelihood leanings for active data-driven rules."""
    out: Dict[str, float] = {}
    selected = set(leanings) if leanings else None

    for lname, entry in fitted.items():
        if selected is not None and lname not in selected:
            continue
        rates_table = entry.get("rates", {})
        total = 0.0
        any_active = False
        for rule in active_rules:
            pair = rates_table.get(rule.name)
            if pair is None:
                continue
            any_active = True
            against, toward = pair
            k = hit_counts.get(rule.name, 0)
            total += k * math.log(toward / against) - words * (toward - against) / 1000.0
        if any_active:
            out[lname] = total
    return out


def rule_rates(rule: Rule, fitted: Mapping[str, dict]) -> Dict[str, Tuple[float, float]]:
    """Return `{leaning_name: (against_rate, toward_rate)}` for one rule."""
    return {
        lname: tuple(entry["rates"][rule.name])
        for lname, entry in fitted.items()
        if rule.name in entry.get("rates", {})
    }
