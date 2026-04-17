# Research: Unified Guide Search System (003)

**Date**: 2026-04-06  
**Researcher**: AI Planning Agent  
**Purpose**: Resolve technical unknowns for implementing search tools across Bilibili, NGA, and Bing

---

## Research Findings

### 1. Bilibili Search Implementation

**Decision**: Use `bilibili_api` Python library with Credential-based authentication

**Rationale**: 
- The 001-pixel-pet-companion feature already implements a complete Bilibili MCP server using bilibili_api
- Provides official API access with proper rate limiting and error handling
- Supports search_by_type for video searches with multiple order options (totalrank, click, pubdate, dm)
- Returns structured data including: bvid, title, author, play count, danmaku count, duration, description

**Implementation Pattern**:
```python
from bilibili_api import search, Credential

result = await search.search_by_type(
    keyword=keyword,
    search_type=search.SearchObjectType.VIDEO,
    page=1,
    order_type=search.OrderVideo.TOTALRANK,
)
```

**Authentication Pattern** (from mcp_server.py):
- Credentials stored in JSON file: sessdata, bili_jct, buvid3, dedeuserid
- QR code login flow using QrCodeLogin class
- Auto-check credential validity using user.User.get_user_info()

**Alternatives considered**:
- Playwright scraping: Rejected because bilibili_api provides more reliable API access
- Third-party APIs: Rejected due to dependency on external services

---

### 2. NGA Search Implementation

**Decision**: Use Playwright web scraping with result parsing

**Rationale**:
- NGA does not provide an official public API for search
- Playwright can navigate search pages and extract forum post data
- Existing codebase already has PlaywrightMCPWrapper pattern to build upon

**Implementation Pattern**:
- Navigate to `https://nga.178.com/thread.php?key={encoded_query}`
- Extract post elements: title, URL, author, reply count, excerpt
- Handle pagination if needed
- Parse HTML using selectors (e.g., `.topicrow` for topic rows)

**Alternatives considered**:
- RSS feeds: Limited availability and outdated
- Third-party APIs: Unreliable and against NGA ToS

---

### 3. Bing Search Implementation

**Decision**: Use Playwright web scraping (Bing Search API not available without subscription)

**Rationale**:
- Bing Search API requires Azure subscription and API key
- Playwright can reliably scrape Bing search results
- Bing has less aggressive anti-bot measures compared to other search engines

**Implementation Pattern**:
- Navigate to `https://www.bing.com/search?q={encoded_query}`
- Extract result elements: title, URL, description snippet, source domain
- Handle pagination with `&first={offset}` parameter
- Parse HTML using selectors (e.g., `.b_algo` for result blocks)

**Alternatives considered**:
- Bing Search API v7: Rejected due to cost and subscription requirement
- DuckDuckGo: Less comprehensive results for Chinese game content
- Google Search: More aggressive bot detection

---

### 4. LangChain BaseTool Pattern

**Decision**: Implement all search tools as subclasses of `langchain_core.tools.BaseTool`

**Rationale**:
- Constitution requirement for 003特性 mandates BaseTool usage
- Provides consistent interface across all tools
- Supports async execution naturally
- Integrates seamlessly with LangChain agent frameworks

**Implementation Pattern**:
```python
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

class BilibiliSearchInput(BaseModel):
    query: str = Field(description="Search query")
    max_results: int = Field(default=5, description="Maximum results to return")

class BilibiliSearchTool(BaseTool):
    name: str = "bilibili_search"
    description: str = "Search Bilibili for video guides"
    args_schema: type[BaseModel] = BilibiliSearchInput
    
    async def _arun(self, query: str, max_results: int = 5) -> str:
        # Implementation here
        pass
```

**Alternatives considered**:
- @tool decorator: Rejected - doesn't provide structured input schema
- Custom tool classes: Rejected - not LangChain compatible

---

### 5. Parallel Execution Strategy

**Decision**: Use `asyncio.gather()` with individual exception handling

**Rationale**:
- Python asyncio provides native support for concurrent execution
- Each search tool is async, making gather() natural fit
- Allows partial failure (some sources succeed while others fail)
- Timeout can be applied at gather level

**Implementation Pattern**:
```python
async def search_all(query: str, max_results: int = 5) -> UnifiedSearchResponse:
    tasks = [
        self._search_with_timeout(bilibili_tool, query, max_results),
        self._search_with_timeout(nga_tool, query, max_results),
        self._search_with_timeout(bing_tool, query, max_results),
    ]
    
    results = await asyncio.gather(*tasks, return_exceptions=True)
    # Process results, handling exceptions as partial failures
```

**Alternatives considered**:
- ThreadPoolExecutor: Rejected - unnecessary for I/O-bound operations
- Third-party async libraries: Rejected - adds unnecessary dependencies

---

### 6. Rate Limiting Strategy

**Decision**: Implement request throttling without caching (as per spec clarification)

**Rationale**:
- Spec explicitly states "No caching - each search directly calls API"
- Need to prevent hitting rate limits on external services
- Simple throttling is sufficient for single-user desktop app

**Implementation Pattern**:
- Track last request timestamp per source
- Add delay if requests are too frequent (e.g., min 1 second between requests)
- Return user-friendly message if rate limited

**Alternatives considered**:
- Caching layer: Explicitly rejected per spec
- Exponential backoff: Overkill for expected usage patterns

---

### 7. Result Structuring

**Decision**: Use Pydantic v2 models for all search results

**Rationale**:
- Constitution requirement mandates structured results as Pydantic models
- Provides automatic validation and serialization
- Enables IDE autocomplete and type checking
- Easy conversion to JSON for LangChain compatibility

**Model Hierarchy**:
```python
class SearchResult(BaseModel):
    title: str
    summary: str
    url: str
    source: Literal["bilibili", "nga", "bing"]
    relevance_score: float = 0.0

class VideoResult(SearchResult):
    view_count: int = 0
    duration: str = ""

class ForumPostResult(SearchResult):
    reply_count: int = 0
    author: str = ""

class WebPageResult(SearchResult):
    domain: str = ""
```

**Alternatives considered**:
- Dataclasses: Rejected - Pydantic provides better validation and JSON serialization
- Dicts: Rejected - no type safety or validation

---

## Unknowns Resolved

| Unknown | Resolution |
|---------|------------|
| Bilibili API access | Use bilibili_api library with credential-based auth |
| NGA search method | Playwright web scraping (no official API) |
| Bing search method | Playwright web scraping (API requires subscription) |
| Authentication flow | QR code login for Bilibili, no auth for NGA/Bing |
| Parallel execution | asyncio.gather() with exception handling |
| Rate limiting | Simple throttling without caching |
| Result structure | Pydantic models per constitution requirement |

---

## Technology Stack Confirmation

All technologies confirmed as approved per constitution:

- ✅ Python 3.11+
- ✅ LangChain 1.0
- ✅ Playwright (for NGA/Bing scraping)
- ✅ Pydantic v2
- ✅ bilibili_api (Python library)

No new technologies required beyond approved list.
