from dataclasses import dataclass
from typing import Any


@dataclass
class AdapterSyncResult:
    """Explicitly labels whether synced data comes from a live API or MockAdapter."""

    provider: str
    is_mock: bool
    data_origin: str  # measured | estimated | unavailable
    records: list[dict[str, Any]]
