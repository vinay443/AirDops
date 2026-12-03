"""Remembers the last known case battery (pure logic, unit tested).

The case level only travels in adverts from a bud that is in the case (see
``advert.py``). Once both buds are out, the AirPods report the case as
"unknown", so we keep the last valid reading, in memory and in a small file
next to state.json, and show it as "last seen" until a new one arrives.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Optional

from .advert import PodsStatus

# A reading this recent counts as live: the in-case bud only sends every
# second or two, alternating with the bud in your ear.
FRESH_S = 30.0
# Write the file at most this often when only the "seen" time moves.
SAVE_EVERY_S = 300.0


@dataclass(frozen=True)
class CaseReading:
    level: int  # percent
    charging: bool
    seen: float  # Unix time of the last valid reading
    model_id: int

    def to_dict(self) -> dict[str, Any]:
        return {"level": self.level, "charging": self.charging, "seen": self.seen, "model_id": self.model_id}

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Optional["CaseReading"]:
        level, charging, seen, model = raw.get("level"), raw.get("charging"), raw.get("seen"), raw.get("model_id")
        if not (isinstance(level, int) and not isinstance(level, bool) and 0 <= level <= 100):
            return None
        if not isinstance(seen, (int, float)) or isinstance(seen, bool) or seen <= 0:
            return None
        if not isinstance(model, int) or isinstance(model, bool):
            return None
        return cls(level, bool(charging), float(seen), model)


def age_text(seconds: float) -> str:
    """'just now', '12 min ago', '3 h ago', '2 d ago'."""
    s = max(0.0, seconds)
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{int(s // 60)} min ago"
    if s < 86400:
        return f"{int(s // 3600)} h ago"
    return f"{int(s // 86400)} d ago"


class CaseCache:
    def __init__(
        self,
        load: Callable[[], dict[str, Any]],
        save: Callable[[dict[str, Any]], None],
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._save = save
        self._clock = clock
        self.reading: Optional[CaseReading] = None
        try:
            self.reading = CaseReading.from_dict(load() or {})
        except Exception:  # noqa: BLE001 - a broken file just means no memory
            self.reading = None
        self._saved: Optional[CaseReading] = self.reading

    def update(self, pods: PodsStatus) -> bool:
        """Take a new advert. Returns True when what the UI shows changed."""
        if pods.single_unit or pods.case_battery is None:
            return False
        old = self.reading
        new = CaseReading(pods.case_battery, pods.case_charging, self._clock(), pods.model_id)
        self.reading = new
        saved = self._saved
        if (
            saved is None
            or (saved.level, saved.charging, saved.model_id) != (new.level, new.charging, new.model_id)
            or new.seen - saved.seen >= SAVE_EVERY_S
        ):
            try:
                self._save(new.to_dict())
                self._saved = new
            except Exception:  # noqa: BLE001
                pass
        return (
            old is None
            or (old.level, old.charging, old.model_id) != (new.level, new.charging, new.model_id)
            or not self.is_fresh(old)
        )

    def for_model(self, model_id: int) -> Optional[CaseReading]:
        r = self.reading
        return r if r is not None and r.model_id == model_id else None

    def age(self, reading: CaseReading) -> float:
        return max(0.0, self._clock() - reading.seen)

    def is_fresh(self, reading: CaseReading) -> bool:
        return self.age(reading) < FRESH_S
