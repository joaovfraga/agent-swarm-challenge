from typing import List, Dict, Any, Optional
import asyncio
from tavily import TavilyClient

from src.config.settings import settings


class WebSearchService:
    def __init__(self):
        # Tavily API key (free tier available)
        self.api_key = getattr(settings, 'web_search_api_key', None)
        self.client = TavilyClient(api_key=self.api_key) if self.api_key else None

    async def search(self, query: str, max_results: int = 3) -> List[Dict[str, Any]]:
        """Search the web for current information"""
        
        if not self.client:
            # Fallback when no API key
            return [{
                "title": "Web search not configured",
                "content": f"No web search API key configured. Using general knowledge for: {query}",
                "url": "https://example.com",
                "score": 0.5
            }]
        
        try:
            # Use Tavily for web search
            results = await asyncio.to_thread(
                self.client.search,
                query=query,
                search_depth="basic",
                max_results=max_results,
                exclude_domains=["infinitepay.io"]  # Avoid InfinitePay results in general search
            )
            
            formatted_results = []
            for result in results.get('results', []):
                formatted_results.append({
                    "title": result.get('title', ''),
                    "content": result.get('content', ''),
                    "url": result.get('url', ''),
                    "score": result.get('score', 0.5)
                })
            
            return formatted_results
            
        except Exception as e:
            return [{
                "title": "Web search failed", 
                "content": f"Could not retrieve current information about: {query}",
                "url": "https://example.com",
                "score": 0.3,
                "error": str(e)
            }]

    def is_available(self) -> bool:
        """Check if web search is configured and available"""
        return self.client is not None