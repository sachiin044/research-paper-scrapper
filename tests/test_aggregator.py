import pytest
from app.services.aggregator import _normalize_title

def test_normalize_title():
    assert _normalize_title("A  bC d ") == "abcd"
    assert _normalize_title("The Title: A Case Study (2020)") == "thetitleacasestudy2020"
    assert _normalize_title(None) == ""
    assert _normalize_title("") == ""

@pytest.mark.asyncio
async def test_aggregator_starts_adapters():
    # We will mock API responses in full testing, but here is a simple stub structure
    pass
