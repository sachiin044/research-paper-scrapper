from fastapi import APIRouter
from app.models.schemas import SearchRequest, SearchResponse
from app.services.aggregator import aggregate_search

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("", response_model=SearchResponse)
async def search_papers(request: SearchRequest):
    papers = await aggregate_search(request)
    
    # Final safety catch for any empty titles that slip through
    valid_papers = [p for p in papers if p.title and p.title.strip()]
    
    return SearchResponse(
        query=request.keywords,
        results_count=len(valid_papers),
        results=valid_papers
    )
