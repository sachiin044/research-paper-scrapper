# Research Search Engine API

A high-performance, asynchronous FastAPI backend designed to aggregate and deduplicate scientific research papers from official sources.

## Data Sources
- [arXiv API](http://export.arxiv.org/api/query)
- [Semantic Scholar](https://api.semanticscholar.org/graph/v1/paper/search)
- [Crossref](https://api.crossref.org/)
- [PubMed (E-utilities)](https://eutils.ncbi.nlm.nih.gov/)
- [CORE API](https://api.core.ac.uk/v3/)

## Prerequisites
- Python 3.11+
- Docker (optional)

## Setup

1. **Clone and setup env:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configuration:**
   Copy `.env.example` to `.env` and fill in necessary keys (like CORE API key and CrossRef email).
   ```bash
   cp .env.example .env
   ```

3. **Run locally:**
   ```bash
   uvicorn app.main:app --reload
   ```

4. **Run via Docker:**
   ```bash
   docker build -t research-api .
   docker run -p 8000:8000 --env-file .env research-api
   ```

## Usage

```bash
curl -X 'POST' \
  'http://localhost:8000/search' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "keywords": "robotics automation",
  "days": 30
}'
```

Returns deduplicated results from all sources sorted by date.

## Testing
```bash
pytest tests/
```
