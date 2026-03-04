import httpx
import logging
from typing import List
from datetime import datetime, timezone, timedelta

from app.models.schemas import SearchRequest, PaperResponse
from app.services.base import BaseSearchAdapter
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class CrossrefAdapter(BaseSearchAdapter):
    source_name = "crossref"
    base_url = "https://api.crossref.org/works"
    
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        results = []
        try:
            params = {
                "query": request.and_quoted_query(" "),
                "rows": 500, # Large batch as limit is gone
                "sort": "published",
                "order": "desc",
                "select": "title,created,link,DOI,URL"
            }
            
            # CrossRef polite pool
            headers = {}
            if settings.crossref_email:
                headers["User-Agent"] = f"ResearchAPI/1.0 (mailto:{settings.crossref_email})"
                
            response = await self.client.get(self.base_url, params=params, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            items = data.get("message", {}).get("items", [])
            
            cutoff_date = None
            if request.days:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=request.days)
                
            for item in items:
                # Crossref date structure is deeply nested
                created_date_parts = item.get("created", {}).get("date-parts", [[]])[0]
                published_date = None
                
                if len(created_date_parts) >= 3:
                    try:
                        published_date = datetime(
                            year=created_date_parts[0],
                            month=created_date_parts[1],
                            day=created_date_parts[2],
                            tzinfo=timezone.utc
                        )
                    except ValueError:
                        pass
                elif len(created_date_parts) == 1:
                    try:
                        published_date = datetime(year=created_date_parts[0], month=1, day=1, tzinfo=timezone.utc)
                    except ValueError:
                        pass
                
                if cutoff_date and published_date and published_date < cutoff_date:
                    continue
                    
                title_list = item.get("title", [])
                title = title_list[0] if title_list else "Unknown Title"
                
                doi = item.get("DOI")
                
                pdf_url = None
                for link in item.get("link", []):
                    if link.get("content-type") == "application/pdf":
                        pdf_url = link.get("URL")
                        break
                
                url = pdf_url or item.get("URL") or (f"https://doi.org/{doi}" if doi else None)
                        
                results.append(PaperResponse(
                    title=title,
                    url=url,
                    published_date=published_date.isoformat() if published_date else None,
                    doi=doi
                ))
                
        except Exception as e:
            logger.error(f"CrossrefAdapter Error: {e}")
            
        return results
