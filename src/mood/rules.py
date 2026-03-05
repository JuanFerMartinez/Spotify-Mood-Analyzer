from __future__ import annotations

from typing import Any


def label_mood(valence: float, energy: float) -> str:
    if valence >= 0.6 and energy >= 0.6:
        return "happy"
    if valence < 0.4 and energy >= 0.6:
        return "angry"
    if valence >= 0.6 and energy < 0.4:
        return "relaxed"
    return "sad"


def add_rule_based_mood(row: dict[str, Any]) -> dict[str, Any]:
    valence = float(row.get("valence", 0.0) or 0.0)
    energy = float(row.get("energy", 0.0) or 0.0)
    return {**row, "mood": label_mood(valence, energy)}
