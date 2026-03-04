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

async def aggregate_search(request: SearchRequest) -> Dict[str, List[PaperResponse]]:
    """Aggregate search results from multiple APIs grouped by keyword."""
    
    limits = httpx.Limits(max_connections=settings.max_concurrent_requests)
    timeout = httpx.Timeout(settings.timeout_seconds)
    
    grouped_results: Dict[str, List[PaperResponse]] = {}
    
    async with httpx.AsyncClient(limits=limits, timeout=timeout) as client:
        # We'll process each keyword (or comma-separated set) independently as requested
        for keyword in request.keyword_list:
            # Create a temporary request for just this keyword
            single_request = SearchRequest(keywords=keyword, days=request.days)
            
            adapters = [
                ArxivAdapter(client),
                SemanticScholarAdapter(client),
                CrossrefAdapter(client),
                PubMedAdapter(client),
                CoreAdapter(client)
            ]
            
            # Execute concurrent tasks for this specific keyword
            tasks = [adapter.search(single_request) for adapter in adapters]
            results_lists = await asyncio.gather(*tasks, return_exceptions=True)
            
            kw_papers: List[PaperResponse] = []
            for result in results_lists:
                if isinstance(result, list):
                    kw_papers.extend(result)
                elif isinstance(result, Exception):
                    logger.error(f"A search adapter failed for keyword '{keyword}': {result}")
            
            # Deduplication for this keyword
            deduped_kw_papers: List[PaperResponse] = []
            seen_dois = set()
            seen_titles = set()
            
            for paper in kw_papers:
                if not paper.title or not paper.title.strip():
                    continue
                    
                is_duplicate = False
                
                # RELEVANCE FILTER: Ensure keyword is actually in the title
                # We normalize both for comparison. 
                # For multi-word keywords like "Embodied AI", we require all words to match.
                norm_title_low = paper.title.lower()
                kw_words = [w.lower() for w in keyword.split() if len(w) > 1]
                if not all(w in norm_title_low for w in kw_words):
                    continue # Skip irrelevant results
                
                if paper.doi:
                    doi_lower = paper.doi.lower()
                    if doi_lower in seen_dois:
                        is_duplicate = True
                    else:
                        seen_dois.add(doi_lower)
                        
                if not is_duplicate and paper.title:
                    norm_title = _normalize_title(paper.title)
                    if len(norm_title) > 10:
                        if norm_title in seen_titles:
                            is_duplicate = True
                        else:
                            seen_titles.add(norm_title)
                            
                if not is_duplicate:
                    deduped_kw_papers.append(paper)
            
            # Optional semantic deduplication stub
            deduped_kw_papers = semantic_deduplicate(deduped_kw_papers)
            
            # Sort newest first
            deduped_kw_papers.sort(key=lambda p: p.published_date or "0000-00-00T00:00:00Z", reverse=True)
            
            grouped_results[keyword] = deduped_kw_papers[:15]
            
    return grouped_results
