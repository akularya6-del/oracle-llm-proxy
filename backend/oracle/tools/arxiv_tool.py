import urllib.parse
import xml.etree.ElementTree as ET

import httpx


class ArxivClient:
    """
    Client for arXiv API.
    Used for retrieving pre-prints in technical/CS domains.
    """

    BASE_URL = "http://export.arxiv.org/api/query"

    @staticmethod
    async def search(query: str, max_results: int = 5) -> list[dict]:
        """Search arXiv for papers matching the query."""
        # Simple heuristic: wrap in all:()
        encoded_query = urllib.parse.quote(f"all:{query}")
        url = (
            f"{ArxivClient.BASE_URL}?search_query={encoded_query}&start=0&max_results={max_results}"
        )

        async with httpx.AsyncClient() as client:
            response = await client.get(url, timeout=10.0)

            if response.status_code != 200:
                return []

            # Parse XML
            root = ET.fromstring(response.text)

            ns = {"atom": "http://www.w3.org/2005/Atom"}
            papers = []

            for entry in root.findall("atom:entry", ns):
                t_node = entry.find("atom:title", ns)
                title = t_node.text.replace("\n", " ") if t_node is not None and t_node.text else ""

                s_node = entry.find("atom:summary", ns)
                summary = (
                    s_node.text.replace("\n", " ") if s_node is not None and s_node.text else ""
                )

                id_node = entry.find("atom:id", ns)
                url = str(id_node.text) if id_node is not None and id_node.text else ""

                # Get PDF link
                pdf_link = None
                for link in entry.findall("atom:link", ns):
                    if link.get("title") == "pdf":
                        pdf_link = link.get("href")

                papers.append(
                    {"title": title, "abstract": summary, "url": url, "pdf_url": pdf_link}
                )

            return papers


arxiv_client = ArxivClient()
