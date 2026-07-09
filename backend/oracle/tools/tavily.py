from oracle.config import get_settings


class TavilySearchClient:
    """Client for Tavily Search API to gather external evidence."""

    def __init__(self):
        self.settings = get_settings()
        self.api_key = self.settings.tools.TAVILY_API_KEY
        self.base_url = "https://api.tavily.com"

    async def search(
        self, query: str, search_depth: str = "advanced", max_results: int = 5
    ) -> dict:
        """Execute a web search using Tavily."""
        # Stub for Phase 1
        return {"results": []}


tavily_client = TavilySearchClient()
