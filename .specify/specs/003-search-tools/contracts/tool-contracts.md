# Tool Interface Contracts (003-search-tools)

**Date**: 2026-04-06  
**Purpose**: Define the contract between AI agents and the Unified Guide Search System

---

## Overview

This document defines the contract for invoking search tools. All tools follow the LangChain BaseTool interface standard and can be used directly by LangChain agents without modification.

---

## Tool Registry

| Tool Name | Class | Description | Async |
|-----------|-------|-------------|-------|
| `bilibili_search` | `BilibiliSearchTool` | Search Bilibili for video guides | ✅ |
| `nga_search` | `NGASearchTool` | Search NGA forums for game discussions | ✅ |
| `bing_search` | `BingSearchTool` | General web search via Bing | ✅ |
| `unified_search` | `UnifiedSearchTool` | Parallel search across all sources | ✅ |

---

## Tool Contract: bilibili_search

### Interface

```python
class BilibiliSearchTool(BaseTool):
    name: str = "bilibili_search"
    description: str = "Search Bilibili for video game guides and tutorials"
    args_schema: type[BaseModel] = BilibiliSearchInput
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5
    ) -> str:
        """
        Execute Bilibili search and return JSON results.
        
        Args:
            query: Search query (e.g., "原神攻略", "Elden Ring guide")
            max_results: Maximum number of results (1-20, default 5)
        
        Returns:
            JSON string containing list of VideoResult objects
        """
```

### Input Schema

| Parameter | Type | Required | Default | Range | Description |
|-----------|------|----------|---------|-------|-------------|
| `query` | `str` | ✅ | - | 1-100 chars | Search query string |
| `max_results` | `int` | ❌ | 5 | 1-20 | Maximum results to return |

### Output Schema

Returns JSON array of VideoResult objects:

```json
[
  {
    "title": "string",
    "summary": "string",
    "url": "string (URL)",
    "source": "bilibili",
    "relevance_score": "float (0.0-1.0)",
    "view_count": "integer",
    "duration": "string (MM:SS)",
    "author": "string",
    "bvid": "string",
    "danmaku_count": "integer"
  }
]
```

### Error Handling

| Error Type | HTTP Status | Description | Recovery |
|------------|-------------|-------------|----------|
| `AuthenticationError` | 401 | Bilibili credentials expired | Prompt user to re-login |
| `RateLimitError` | 429 | Too many requests | Wait and retry |
| `SearchTimeoutError` | 504 | Search took too long | Return partial results |
| `ValidationError` | 400 | Invalid input parameters | Return error details |

---

## Tool Contract: nga_search

### Interface

```python
class NGASearchTool(BaseTool):
    name: str = "nga_search"
    description: str = "Search NGA forums for game guides and discussions"
    args_schema: type[BaseModel] = NGASearchInput
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5
    ) -> str:
        """
        Execute NGA forum search and return JSON results.
        
        Args:
            query: Search query (e.g., "魔兽世界职业推荐")
            max_results: Maximum number of results (1-20, default 5)
        
        Returns:
            JSON string containing list of ForumPostResult objects
        """
```

### Input Schema

| Parameter | Type | Required | Default | Range | Description |
|-----------|------|----------|---------|-------|-------------|
| `query` | `str` | ✅ | - | 1-500 chars | Search query string |
| `max_results` | `int` | ❌ | 5 | 1-20 | Maximum results to return |

### Output Schema

Returns JSON array of ForumPostResult objects:

```json
[
  {
    "title": "string",
    "summary": "string",
    "url": "string (URL)",
    "source": "nga",
    "relevance_score": "float (0.0-1.0)",
    "reply_count": "integer",
    "author": "string",
    "tid": "integer"
  }
]
```

### Error Handling

| Error Type | Description | Recovery |
|------------|-------------|----------|
| `BrowserNotAvailableError` | Playwright browser not initialized | Initialize browser first |
| `SearchTimeoutError` | Search took too long | Return empty results |
| `PlaywrightMCPError` | Web scraping failed | Log error, return empty |

---

## Tool Contract: bing_search

### Interface

```python
class BingSearchTool(BaseTool):
    name: str = "bing_search"
    description: str = "Search the web for game guides and information via Bing"
    args_schema: type[BaseModel] = BingSearchInput
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5
    ) -> str:
        """
        Execute Bing web search and return JSON results.
        
        Args:
            query: Search query (e.g., "Cyberpunk 2077 walkthrough")
            max_results: Maximum number of results (1-20, default 5)
        
        Returns:
            JSON string containing list of WebPageResult objects
        """
```

### Input Schema

| Parameter | Type | Required | Default | Range | Description |
|-----------|------|----------|---------|-------|-------------|
| `query` | `str` | ✅ | - | 1-500 chars | Search query string |
| `max_results` | `int` | ❌ | 5 | 1-20 | Maximum results to return |

### Output Schema

Returns JSON array of WebPageResult objects:

```json
[
  {
    "title": "string",
    "summary": "string",
    "url": "string (URL)",
    "source": "bing",
    "relevance_score": "float (0.0-1.0)",
    "domain": "string"
  }
]
```

### Error Handling

| Error Type | Description | Recovery |
|------------|-------------|----------|
| `BrowserNotAvailableError` | Playwright browser not initialized | Initialize browser first |
| `SearchTimeoutError` | Search took too long | Return empty results |
| `PlaywrightMCPError` | Web scraping failed | Log error, return empty |

---

## Tool Contract: unified_search

### Interface

```python
class UnifiedSearchTool(BaseTool):
    name: str = "unified_search"
    description: str = "Search across Bilibili, NGA, and Bing simultaneously for comprehensive game guides"
    args_schema: type[BaseModel] = UnifiedSearchInput
    
    async def _arun(
        self, 
        query: str, 
        max_results: int = 5,
        sources: List[str] = ["bilibili", "nga", "bing"]
    ) -> str:
        """
        Execute parallel search across multiple sources.
        
        Args:
            query: Search query
            max_results: Maximum results per source (1-20, default 5)
            sources: List of sources to search (default: all)
        
        Returns:
            JSON string containing UnifiedSearchResponse
        """
```

### Input Schema

| Parameter | Type | Required | Default | Range | Description |
|-----------|------|----------|---------|-------|-------------|
| `query` | `str` | ✅ | - | 1-500 chars | Search query string |
| `max_results` | `int` | ❌ | 5 | 1-20 | Results per source |
| `sources` | `List[str]` | ❌ | ["bilibili", "nga", "bing"] | Subset | Sources to search |

### Output Schema

Returns UnifiedSearchResponse object:

```json
{
  "query": "string",
  "results_by_source": {
    "bilibili": [VideoResult],
    "nga": [ForumPostResult],
    "bing": [WebPageResult]
  },
  "total_results": "integer",
  "execution_time": "float (seconds)",
  "partial_failure": ["string"] | null,
  "timestamp": "ISO 8601 datetime"
}
```

### Error Handling

| Error Type | Description | Recovery |
|------------|-------------|----------|
| `PartialSearchFailure` | Some sources failed | Return results from successful sources |
| `AllSourcesFailed` | All searches failed | Return error with details |
| `TimeoutError` | Overall timeout exceeded | Return partial results |

---

## Common Response Patterns

### Success Response

```json
{
  "success": true,
  "data": [...],
  "count": 5,
  "source": "bilibili"
}
```

### Error Response

```json
{
  "success": false,
  "error": {
    "type": "RateLimitError",
    "message": "Too many requests, please try again in 60 seconds",
    "code": 429
  }
}
```

### Partial Success (Unified Search)

```json
{
  "query": "Elden Ring guide",
  "results_by_source": {
    "bilibili": [...],
    "nga": [...],
    "bing": []
  },
  "total_results": 8,
  "execution_time": 3.45,
  "partial_failure": ["bing"],
  "timestamp": "2026-04-06T10:30:00Z"
}
```

---

## Usage Examples

### Single Source Search

```python
from backend.src.mcp.search_tools import BilibiliSearchTool

tool = BilibiliSearchTool()
result = await tool.ainvoke({"query": "原神攻略", "max_results": 3})
# Returns JSON string with VideoResult array
```

### Parallel Search

```python
from backend.src.mcp.search_tools import UnifiedSearchTool

tool = UnifiedSearchTool()
result = await tool.ainvoke({
    "query": "Elden Ring boss guide",
    "max_results": 5,
    "sources": ["bilibili", "nga"]
})
# Returns JSON string with UnifiedSearchResponse
```

### With LangChain Agent

```python
from langchain.agents import initialize_agent, Tool
from backend.src.mcp.search_tools import UnifiedSearchTool

search_tool = UnifiedSearchTool()
tools = [
    Tool(
        name=search_tool.name,
        func=search_tool.run,
        description=search_tool.description
    )
]

agent = initialize_agent(tools, llm, agent="zero-shot-react-description")
agent.run("Find guides for Black Myth Wukong")
```

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-04-06 | Initial contract definition |
