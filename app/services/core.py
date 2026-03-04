import httpx
import logging
from typing import List
from datetime import datetime, timezone, timedelta

from app.models.schemas import SearchRequest, PaperResponse
from app.services.base import BaseSearchAdapter
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class CoreAdapter(BaseSearchAdapter):
    source_name = "core"
    base_url = "https://api.core.ac.uk/v3/search/works"
    
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        results = []
        try:
            params = {
                "q": request.and_quoted_query(" AND "),
                "limit": 100, # CORE max per page
            }
            
            headers = {}
            if settings.core_api_key:
                headers["Authorization"] = f"Bearer {settings.core_api_key}"
            else:
                # CORE often requires an API key, fallback empty if none
                pass
                
            response = await self.client.get(self.base_url, params=params, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            
            cutoff_date = None
            if request.days:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=request.days)
                
            for item in data.get("results", []):
                pub_date_str = item.get("publishedDate")
                published_date = None
                
                if pub_date_str:
                    try:
                        published_date = datetime.strptime(pub_date_str.split("T")[0], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    except ValueError:
                        pass
                
                # Check for year only if published date failed to parse
                if not published_date and item.get("yearPublished"):
                    try:
                        published_date = datetime(year=item.get("yearPublished"), month=1, day=1, tzinfo=timezone.utc)
                    except ValueError:
                        pass
                
                if cutoff_date and published_date and published_date < cutoff_date:
                    continue
                    
                pdf_url = item.get("downloadUrl")
                
                doi = next((e.split(":")[1] for e in item.get("identifiers", []) if str(e).startswith("doi:")), None)
                if not doi:
                    doi = item.get("doi")
                    
                url = pdf_url or (f"https://doi.org/{doi}" if doi else None)
                    
                results.append(PaperResponse(
                    title=item.get("title", "Unknown Title"),
                    url=url,
                    published_date=published_date.isoformat() if published_date else None,
                    doi=doi
                ))
                
        except Exception as e:
            logger.error(f"CoreAdapter Error: {e}")
            
        return results
