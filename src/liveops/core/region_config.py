"""Multi-region readiness: region-scoped key prefixes for shared stores."""
from __future__ import annotations


class RegionConfig:
    """Namespaced key construction for a per-region deployment.

    ``RegionConfig("eu-west").key("audit", "2026-12-05")`` →
    ``"liveops:eu-west:audit:2026-12-05"``.
    """

    def __init__(self, region_id: str = "default", namespace: str = "liveops") -> None:
        self.region_id = region_id or "default"
        self.namespace = namespace

    @property
    def key_prefix(self) -> str:
        return f"{self.namespace}:{self.region_id}:"

    def key(self, *parts: str) -> str:
        if not parts:
            return self.key_prefix.rstrip(":")
        return self.key_prefix + ":".join(str(part) for part in parts)
