import httpx
import logging
from typing import List
from datetime import datetime, timezone, timedelta

from app.models.schemas import SearchRequest, PaperResponse
from app.services.base import BaseSearchAdapter
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

class SemanticScholarAdapter(BaseSearchAdapter):
    source_name = "semantic_scholar"
    base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
    
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        results = []
        try:
            params = {
                "query": request.and_quoted_query(" "),
                "limit": 100, # Max allowed by S2 graph API without pagination
                "fields": "title,publicationDate,externalIds,openAccessPdf,url"
            }
            
            headers = {}
            if settings.semantic_scholar_api_key:
                headers["x-api-key"] = settings.semantic_scholar_api_key
                
            response = await self.client.get(self.base_url, params=params, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            
            cutoff_date = None
            if request.days:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=request.days)
                
            for paper in data.get("data", []):
                pub_date_str = paper.get("publicationDate")
                published_date = None
                
                if pub_date_str:
                    try:
                        published_date = datetime.strptime(pub_date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                    except ValueError:
                        pass
                
                if cutoff_date and published_date and published_date < cutoff_date:
                    continue
                                        
                pdf_info = paper.get("openAccessPdf")
                pdf_url = pdf_info.get("url") if pdf_info else None
                s2_url = paper.get("url")
                
                url = pdf_url or s2_url
                
                external_ids = paper.get("externalIds", {})
                doi = external_ids.get("DOI")
                
                results.append(PaperResponse(
                    title=paper.get("title", ""),
                    url=url,
                    published_date=published_date.isoformat() if published_date else None,
                    doi=doi
                ))
                
        except Exception as e:
            logger.error(f"SemanticScholarAdapter Error: {e}")
            
        return results
