"""Error recovery — three paths: continue, compact, backoff."""

import random
import time

MAX_RECOVERY_ATTEMPTS = 3
BACKOFF_BASE = 1.0
BACKOFF_MAX = 30.0

CONTINUATION_MESSAGE = (
    "Output limit hit. Continue directly from where you stopped — "
    "no recap, no repetition. Pick up mid-sentence if needed."
)


def backoff_delay(attempt: int) -> float:
    delay = min(BACKOFF_BASE * (2 ** attempt), BACKOFF_MAX)
    return delay + random.uniform(0, 1)


def classify_error(error_text: str) -> str:
    lowered = error_text.lower()
    if "overlong_prompt" in lowered or ("prompt" in lowered and "long" in lowered):
        return "compact"
    if any(w in lowered for w in ("timeout", "rate", "unavailable", "connection", "429", "503")):
        return "backoff"
    return "fail"