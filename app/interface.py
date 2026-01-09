from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseEnricher(ABC):
    """
    Abstract Product: Defines the interface for all Enricher types.
    """
    @abstractmethod
    async def enrich_profile(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """
        Takes a raw CSV row (dict) and returns enriched data (dict).
        """
        pass