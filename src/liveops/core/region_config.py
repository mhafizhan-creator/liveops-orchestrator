"""Multi-region readiness: region-aware Redis key prefixes."""
from typing import Optional


class RegionConfig:
    """Pluggable region configuration for distributed deployments."""
    def __init__(self, region_id: str = "default"):
        self.region_id = region_id
