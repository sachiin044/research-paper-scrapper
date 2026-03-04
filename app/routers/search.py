from fastapi import APIRouter
from app.models.schemas import SearchRequest, SearchResponse
from app.services.aggregator import aggregate_search

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("", response_model=SearchResponse)
async def search_papers(request: SearchRequest):
    grouped_papers = await aggregate_search(request)
    
    total_count = sum(len(papers) for papers in grouped_papers.values())
    
    return SearchResponse(
        query=request.keywords,
        results_count=total_count,
        results=grouped_papers
    )
