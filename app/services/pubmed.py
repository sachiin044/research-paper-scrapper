import httpx
import logging
from typing import List
from datetime import datetime, timezone, timedelta
import xml.etree.ElementTree as ET

from app.models.schemas import SearchRequest, PaperResponse
from app.services.base import BaseSearchAdapter

logger = logging.getLogger(__name__)

class PubMedAdapter(BaseSearchAdapter):
    source_name = "pubmed"
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    esummary_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        results = []
        try:
            # Step 1: Search for IDs
            search_params = {
                "db": "pubmed",
                "term": request.and_quoted_query(" AND "),
                "retmax": 1000, # Large batch
                "retmode": "json",
                "sort": "date"
            }
            
            if request.days:
                search_params["reldate"] = request.days
                search_params["datetype"] = "pdat"
                
            response = await self.client.get(self.esearch_url, params=search_params)
            response.raise_for_status()
            
            data = response.json()
            id_list = data.get("esearchresult", {}).get("idlist", [])
            
            if not id_list:
                return []
                
            # Step 2: Fetch summaries for those IDs
            summary_params = {
                "db": "pubmed",
                "id": ",".join(id_list),
                "retmode": "json"
            }
            
            summary_resp = await self.client.get(self.esummary_url, params=summary_params)
            summary_resp.raise_for_status()
            
            summary_data = summary_resp.json()
            result_dict = summary_data.get("result", {})
            uids = result_dict.get("uids", [])
            
            for uid in uids:
                item = result_dict.get(uid, {})
                
                title = item.get("title", "")
                if not title or title.strip() == "":
                    # Fallback or skip
                    title = item.get("source", "")
                    if not title or title.strip() == "":
                        continue # Skip empty papers
                
                pub_date_str = item.get("pubdate", "")
                published_date = None
                
                # pubdate format varies (e.g., "2023 Oct 15", "2023", "2023 Oct")
                if pub_date_str:
                    try:
                        # Attempt to extract just the year as fallback
                        year = int(pub_date_str.split()[0])
                        published_date = datetime(year=year, month=1, day=1, tzinfo=timezone.utc)
                    except (ValueError, IndexError):
                        pass
                        
                doi = None
                for article_id in item.get("articleids", []):
                    if article_id.get("idtype") == "doi":
                        doi = article_id.get("value")
                        break
                        
                url = f"https://pubmed.ncbi.nlm.nih.gov/{uid}/"
                        
                results.append(PaperResponse(
                    title=title,
                    url=url,
                    published_date=published_date.isoformat() if published_date else None,
                    doi=doi
                ))
                
        except Exception as e:
            logger.error(f"PubMedAdapter Error: {e}")
            
        return results
