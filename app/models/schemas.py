from pydantic import BaseModel, Field, field_validator
from typing import List, Optional

class SearchRequest(BaseModel):
    keywords: str = Field(..., description="Keywords to search for (comma-separated for AND logic)")
    days: int = Field(..., ge=1, description="Time filter (e.g. last N days)")

    @property
    def keyword_list(self) -> list[str]:
        """Return individual keywords split by comma, stripped of whitespace."""
        return [kw.strip() for kw in self.keywords.split(",") if kw.strip()]

    def and_query(self, sep: str = " AND ") -> str:
        """Join all keywords with `sep` (defaults to ' AND ')."""
        return sep.join(self.keyword_list)

class PaperResponse(BaseModel):
    title: str = Field(..., min_length=2, description="Title of the paper")
    url: Optional[str] = Field(None, description="Direct URL to the public PDF or source page")
    
    # Internal fields used for sorting and deduplication, optionally excluded from response
    published_date: Optional[str] = Field(None, exclude=True)
    doi: Optional[str] = Field(None, exclude=True)
    
    @field_validator('title')
    @classmethod
    def title_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip()

class SearchResponse(BaseModel):
    query: str = Field(..., description="The query string that was executed")
    results_count: int = Field(..., description="Total number of results returned")
    results: List[PaperResponse] = Field(..., description="List of paper metadata")
