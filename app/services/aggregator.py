import asyncio
import httpx
import logging
import re
from typing import List, Dict

from app.models.schemas import SearchRequest, PaperResponse
from app.services.arxiv import ArxivAdapter
from app.services.semantic_scholar import SemanticScholarAdapter
from app.services.crossref import CrossrefAdapter
from app.services.pubmed import PubMedAdapter
from app.services.core import CoreAdapter
from app.config import get_settings
from app.services.advanced import semantic_deduplicate

logger = logging.getLogger(__name__)
settings = get_settings()

def _normalize_title(title: str) -> str:
    """Normalize title for loose deduplication comparison."""
    if not title:
        return ""
    # Lowercase, retain alphanumeric, strip excess spaces
    return re.sub(r'[^a-z0-9]', '', title.lower().strip())

async def aggregate_search(request: SearchRequest) -> List[PaperResponse]:
    """Aggregate search results from multiple APIs concurrently."""
    
    limits = httpx.Limits(max_connections=settings.max_concurrent_requests)
    timeout = httpx.Timeout(settings.timeout_seconds)
    
    async with httpx.AsyncClient(limits=limits, timeout=timeout) as client:
        # Initialize active adapters
        adapters = [
            ArxivAdapter(client),
            SemanticScholarAdapter(client),
            CrossrefAdapter(client),
            PubMedAdapter(client),
            CoreAdapter(client)
        ]
        
        # Execute concurrent tasks
        tasks = [adapter.search(request) for adapter in adapters]
        results_lists = await asyncio.gather(*tasks, return_exceptions=True)
        
    all_papers: List[PaperResponse] = []
    
    for result in results_lists:
        if isinstance(result, list):
            all_papers.extend(result)
        elif isinstance(result, Exception):
            logger.error(f"A search adapter failed globally: {result}")
            
    # Deduplication
    deduped_papers: List[PaperResponse] = []
    seen_dois = set()
    seen_titles = set()
    
    for paper in all_papers:
        if not paper.title or not paper.title.strip():
            continue
            
        is_duplicate = False
        
        # Try dedup by exact DOI
        if paper.doi:
            doi_lower = paper.doi.lower()
            if doi_lower in seen_dois:
                is_duplicate = True
            else:
                seen_dois.add(doi_lower)
                
        # Try dedup by normalized title if no DOI or DOI was fresh
        if not is_duplicate and paper.title:
            norm_title = _normalize_title(paper.title)
            if len(norm_title) > 10:  # Only if title is somewhat descriptive
                if norm_title in seen_titles:
                    is_duplicate = True
                else:
                    seen_titles.add(norm_title)
                    
        if not is_duplicate:
            deduped_papers.append(paper)
            
    # Optional semantic deduplication stub
    deduped_papers = semantic_deduplicate(deduped_papers)
            
    # Sort by safest available date (newest first)
    def sort_key(p: PaperResponse):
        return p.published_date or "0000-00-00T00:00:00Z"
        
    deduped_papers.sort(key=sort_key, reverse=True)
    
    # Return all collected items without an artificial limit
    return deduped_papers
