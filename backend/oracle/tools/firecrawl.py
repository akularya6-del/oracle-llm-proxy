import httpx

from oracle.config import get_settings


class FirecrawlClient:
    """
    Firecrawl API client for deep scraping of complex web pages.
    """

    def __init__(self):
        self.settings = get_settings()
        self.api_key = self.settings.tools.FIRECRAWL_API_KEY
        self.base_url = "https://api.firecrawl.dev/v0"

    async def scrape_url(self, url: str) -> dict:
        """Scrape a single URL."""
        if not self.api_key:
            return {"error": "Firecrawl API key not configured."}

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    f"{self.base_url}/scrape",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={"url": url, "formats": ["markdown"]},
                )
                if response.status_code == 200:
                    return response.json()
                return {"error": f"Status {response.status_code}"}
            except Exception as e:
                return {"error": str(e)}


firecrawl_client = FirecrawlClient()
