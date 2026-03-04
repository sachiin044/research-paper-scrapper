import httpx
import xml.etree.ElementTree as ET
from typing import List
from datetime import datetime, timezone, timedelta
import logging

from app.models.schemas import SearchRequest, PaperResponse
from app.services.base import BaseSearchAdapter

logger = logging.getLogger(__name__)

class ArxivAdapter(BaseSearchAdapter):
    source_name = "arxiv"
    base_url = "http://export.arxiv.org/api/query"
    
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        results = []
        try:
            # arXiv uses standard pagination and sorting
            # We fetch a large number of records since limit is removed, 
            # and rely on the date filter to constrain the result set
            params = {
                "search_query": " AND ".join(f"all:{kw}" for kw in request.quoted_keyword_list),
                "sortBy": "submittedDate",
                "sortOrder": "descending",
                "start": 0,
                "max_results": 2000 # High cap to ensure we get papers within the days limit
            }
            
            response = await self.client.get(self.base_url, params=params)
            response.raise_for_status()
            
            # Parse XML response
            root = ET.fromstring(response.text)
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            arxiv_ns = {'arxiv': 'http://arxiv.org/schemas/atom'}
            
            cutoff_date = None
            if request.days:
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=request.days)
                
            for entry in root.findall('atom:entry', ns):
                # Extract and parse published date
                published_elem = entry.find('atom:published', ns)
                published_str = published_elem.text if published_elem is not None else None
                published_date = None
                
                if published_str:
                    try:
                        published_date = datetime.strptime(published_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
                    except ValueError:
                        pass
                
                # Filter by days limit if applicable
                if cutoff_date and published_date and published_date < cutoff_date:
                    continue  # Skip older papers
                    
                title_elem = entry.find('atom:title', ns)
                title = title_elem.text.replace('\n', ' ').strip() if title_elem is not None else "Unknown Title"
                
                abstract_elem = entry.find('atom:summary', ns)
                abstract = abstract_elem.text.replace('\n', ' ').strip() if abstract_elem is not None else ""
                
                authors = []
                for author in entry.findall('atom:author', ns):
                    name_elem = author.find('atom:name', ns)
                    if name_elem is not None and name_elem.text:
                        authors.append(name_elem.text.strip())
                        
                # ID element as ultimate fallback
                id_elem = entry.find('atom:id', ns)
                entry_id = id_elem.text.strip() if id_elem is not None else None
                
                pdf_url = None
                alt_url = None
                for link in entry.findall('atom:link', ns):
                    rel = link.attrib.get('rel')
                    title = link.attrib.get('title')
                    href = link.attrib.get('href')
                    
                    if title == 'pdf' or (rel == 'related' and link.attrib.get('type') == 'application/pdf'):
                        pdf_url = href
                    elif rel == 'alternate':
                        alt_url = href
                        
                doi = None
                doi_elem = entry.find('arxiv:doi', arxiv_ns)
                if doi_elem is not None:
                    doi = doi_elem.text
                    
                # Robust URL selection: PDF first, then abstract page, then entry ID
                url = pdf_url or alt_url or entry_id or (f"https://arxiv.org/abs/{doi}" if doi else None)

                results.append(PaperResponse(
                    title=title,
                    url=url,
                    published_date=published_date.isoformat() if published_date else None,
                    doi=doi
                ))
                    
        except Exception as e:
            logger.error(f"ArxivAdapter Error: {e}")
            
        return results
