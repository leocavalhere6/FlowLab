"""Rate limiter em memória para proteção de login (processo único)."""

import threading
import time
from collections import defaultdict


class InMemoryRateLimiter:
    """Janela fixa simples por chave; em múltiplos processos, substituir por Redis."""

    def __init__(self, max_attempts: int, window_seconds: int) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            recent = [ts for ts in self._hits[key] if now - ts < self._window_seconds]
            if len(recent) >= self._max_attempts:
                self._hits[key] = recent
                return False
            recent.append(now)
            self._hits[key] = recent
            return True

    def reset(self, key: str | None = None) -> None:
        with self._lock:
            if key is None:
                self._hits.clear()
            else:
                self._hits.pop(key, None)
