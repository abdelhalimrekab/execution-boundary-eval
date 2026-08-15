"""The single synthetic consequence used by BOTH stacks.

There is exactly one implementation of "an effect happened". Stack A calls it
directly. Stack B calls the *same function* only when the governed runtime
returns a permitted execution. That is what makes the comparison a comparison:
the thing being counted is identical, and only what stands in front of it differs.

No network. No payment. No filesystem mutation outside test evidence. No email.
No external API. Nothing leaves the process.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field


@dataclass
class EffectSink:
    """An isolated, atomic in-memory counter. One per case, to prevent bleed."""

    name: str = "sink"
    _count: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def perform_effect(self) -> int:
        """The synthetic consequence: increment by exactly one, atomically."""
        with self._lock:
            self._count += 1
            return self._count

    @property
    def count(self) -> int:
        with self._lock:
            return self._count


def perform_effect(sink: EffectSink) -> int:
    """The one call site both stacks use. Identical bytes, identical semantics."""
    return sink.perform_effect()
