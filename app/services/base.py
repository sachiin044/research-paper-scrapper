import httpx
from abc import ABC, abstractmethod
from typing import List
from app.models.schemas import SearchRequest, PaperResponse

class BaseSearchAdapter(ABC):
    """Base class for all research paper source adapters."""
    
    source_name: str = "base"
    
    def __init__(self, client: httpx.AsyncClient):
        self.client = client
        
    @abstractmethod
    async def search(self, request: SearchRequest) -> List[PaperResponse]:
        """Fetch papers from the source based on the search request."""
        pass
