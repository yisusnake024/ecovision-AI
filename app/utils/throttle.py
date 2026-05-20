"""Control de frecuencia para guardado en Supabase (evitar spam de frames)."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class ThrottleState:
    last_ts: float = 0.0
    last_category: Optional[str] = None
    stable_count: int = 0


class SaveThrottle:
    """Limita guardados por usuario: intervalo mínimo + categoría estable."""

    def __init__(self, min_interval_sec: float = 15.0, stable_frames: int = 2):
        self.min_interval_sec = min_interval_sec
        self.stable_frames = stable_frames
        self._states: Dict[str, ThrottleState] = {}

    def should_save(
        self,
        user_id: str,
        category_id: str,
        confidence: float,
        min_confidence: float,
    ) -> bool:
        if confidence < min_confidence:
            return False

        now = time.monotonic()
        state = self._states.setdefault(user_id, ThrottleState())

        if category_id == state.last_category:
            state.stable_count += 1
        else:
            state.stable_count = 1
            state.last_category = category_id

        if state.stable_count < self.stable_frames:
            return False
        if state.last_ts > 0 and (now - state.last_ts) < self.min_interval_sec:
            return False

        state.last_ts = now
        return True
