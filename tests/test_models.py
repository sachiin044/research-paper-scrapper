import pytest
from app.models.schemas import SearchRequest

def test_search_request_valid():
    req = SearchRequest(keywords="AI", days=10)
    assert req.keywords == "AI"
    assert req.days == 10
