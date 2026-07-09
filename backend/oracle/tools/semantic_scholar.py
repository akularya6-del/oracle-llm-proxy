import httpx


class SemanticScholarClient:
    """
    Client for Semantic Scholar API to retrieve academic papers.
    Used during Phase 6 (Literature Review Pipeline).
    """

    BASE_URL = "https://api.semanticscholar.org/graph/v1"

    @staticmethod
    async def search_papers(query: str, limit: int = 10) -> list[dict]:
        """Search for papers by keyword."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SemanticScholarClient.BASE_URL}/paper/search",
                params={
                    "query": query,
                    "limit": limit,
                    "fields": "title,authors,year,abstract,citationCount,url,openAccessPdf",
                },
                timeout=10.0,
            )

            if response.status_code != 200:
                return []

            data = response.json()
            return data.get("data", [])

    @staticmethod
    async def get_paper_details(paper_id: str) -> dict | None:
        """Get full details and citations for a specific paper."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SemanticScholarClient.BASE_URL}/paper/{paper_id}",
                params={"fields": "title,abstract,citations,references,tldr"},
                timeout=10.0,
            )

            if response.status_code != 200:
                return None

            return response.json()


semantic_scholar = SemanticScholarClient()
