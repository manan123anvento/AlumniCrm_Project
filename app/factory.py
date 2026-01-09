from app.interface import BaseEnricher
from app.impl.grok_enricher import GrokEnricher

class EnricherFactory:
    """
    Factory Class: Creates the specific Enricher instance based on input type.
    """
    @staticmethod
    def get_enricher(provider_type: str) -> BaseEnricher:
        if provider_type.lower() == "grok":
            return GrokEnricher()
        # You can easily add more here:
        # elif provider_type == "exa":
        #     return ExaEnricher()
        else:
            raise ValueError(f"Unknown provider type: {provider_type}")