from app.interface import BaseEnricher
from app.impl.grok_enricher import GrokEnricher
from app.impl.pdl_enricher import PDLPersonEnricher
from app.impl.apollo_enricher import ApolloEnricher
from app.impl.apify_enricher import ApifyEnricher
class EnricherFactory:
    """
    Factory Class: Creates the specific Enricher instance based on input type.
    """
    @staticmethod
    def get_enricher(provider_type: str) -> BaseEnricher:
        if provider_type.lower() == "grok":
            return GrokEnricher()
        elif provider_type == "apollo":
            return ApolloEnricher()
        elif provider_type == "pdl":
            return PDLPersonEnricher()
        elif provider_type == "apify":
            return ApifyEnricher()
        else:
            raise ValueError(f"Unknown provider type: {provider_type}")