from oracle.tools.firecrawl import firecrawl_client
from oracle.tools.semantic_scholar import semantic_scholar
from oracle.tools.tavily import tavily_client


class RetrievalService:
    """
    Unified retrieval service that routes to the appropriate tool based on domain.
    """

    @staticmethod
    async def web_search(query: str, max_results: int = 5) -> list[dict]:
        """Perform a general web search."""
        response = await tavily_client.search(query, max_results=max_results)
        return response.get("results", [])

    @staticmethod
    async def deep_scrape(url: str) -> str:
        """Scrape full content from a URL."""
        response = await firecrawl_client.scrape_url(url)
        if "data" in response and "markdown" in response["data"]:
            return response["data"]["markdown"]
        return ""

    @staticmethod
    async def academic_search(query: str, limit: int = 5) -> list[dict]:
        """Perform an academic literature search."""
        return await semantic_scholar.search_papers(query, limit=limit)


retrieval_engine = RetrievalService()
