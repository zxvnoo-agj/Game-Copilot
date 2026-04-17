# Migration Guide: MCP Search Tools v2

This guide documents the changes from the old MCP toolkit to the new unified search system.

## Overview

The MCP Search Tools v2 introduces a unified search system that supports three data sources:
- **Bilibili**: Video game guides and tutorials
- **NGA**: Forum discussions and guides
- **Bing**: General web search

All tools are implemented as LangChain BaseTool classes and support async execution.

## Breaking Changes

### Tool Names

| Old Tool | New Tool | Status |
|----------|----------|--------|
| `bili_search` | `bilibili_search` | Renamed |
| `web_search` | `bing_search` | Replaced |
| - | `nga_search` | New |
| - | `unified_search` | New |

### Return Format

**Old format**:
```json
{
  "keyword": "原神攻略",
  "count": 10,
  "videos": [...]
}
```

**New format**:
```json
{
  "success": true,
  "query": "原神攻略",
  "count": 5,
  "results": [
    {
      "title": "...",
      "summary": "...",
      "url": "...",
      "source": "bilibili",
      "relevance_score": 0.95,
      "view_count": 520000,
      "duration": "25:30",
      "author": "...",
      "bvid": "...",
      "danmaku_count": 12345
    }
  ]
}
```

## New Features

### 1. Unified Search

Search across all three sources simultaneously:

```python
from mcp import UnifiedSearchTool

tool = UnifiedSearchTool()
result = await tool.ainvoke({
    "query": "Elden Ring guide",
    "max_results": 5,
    "sources": ["bilibili", "nga", "bing"]  # Optional
})
```

### 2. Structured Results

All results now follow a consistent structure:
- `title`: Result title
- `summary`: Brief description
- `url`: Direct link
- `source`: Source identifier
- `relevance_score`: Relevance ranking (0.0-1.0)

### 3. Parallel Execution

Unified search executes all sources concurrently with:
- Individual timeout handling (10s per source)
- Partial failure support
- Execution time tracking

### 4. Error Handling

New exception types for better error handling:
- `AuthenticationError`: Bilibili auth issues
- `RateLimitError`: Rate limiting
- `SearchTimeoutError`: Search timeouts
- `PartialSearchFailure`: Some sources failed

## Usage Examples

### Single Source Search

```python
from mcp import BilibiliSearchTool, NGASearchTool, BingSearchTool

# Bilibili
bilibili_tool = BilibiliSearchTool()
result = await bilibili_tool.ainvoke({"query": "原神攻略", "max_results": 3})

# NGA
nga_tool = NGASearchTool()
result = await nga_tool.ainvoke({"query": "魔兽世界职业推荐"})

# Bing
bing_tool = BingSearchTool()
result = await bing_tool.ainvoke({"query": "Cyberpunk 2077 walkthrough"})
```

### With LangChain Agent

```python
from langchain.agents import initialize_agent, Tool
from mcp import BilibiliSearchTool, UnifiedSearchTool

bilibili_tool = BilibiliSearchTool()
unified_tool = UnifiedSearchTool()

tools = [
    Tool(
        name=bilibili_tool.name,
        func=bilibili_tool.run,
        description="Search Bilibili for video guides"
    ),
    Tool(
        name=unified_tool.name,
        func=unified_tool.run,
        description="Search across all sources"
    ),
]

agent = initialize_agent(tools, llm, agent="zero-shot-react-description")
```

## Authentication

### Bilibili

Bilibili requires authentication. Use the `BilibiliAuth` class:

```python
from mcp.auth.bilibili_auth import BilibiliAuth

auth = BilibiliAuth()

# Start login flow
result = await auth.login_interactive()
print(result['qrcode_terminal'])  # Display QR code

# Check status
status = await auth.check_login_status()
```

Credentials are automatically saved to `backend/src/mcp/auth/bili_credential.json`.

## Configuration

Create a `.env` file in `backend/`:

```env
BILIBILI_CREDENTIAL_PATH=./src/mcp/auth/bili_credential.json
SEARCH_TIMEOUT=10
RATE_LIMIT_DELAY=1
DEFAULT_MAX_RESULTS=5
```

## Testing

Run all tests:

```bash
cd backend
pytest tests/mcp/ -v
```

Run specific test files:

```bash
pytest tests/mcp/test_bilibili_search.py -v
pytest tests/mcp/test_nga_search.py -v
pytest tests/mcp/test_bing_search.py -v
pytest tests/mcp/test_parallel_search.py -v
```

## Deprecated Features

The following features are deprecated and will be removed in a future version:

- Old `mcp_toolkit.py` tools (use `mcp_toolkit_v2.py` instead)
- Direct dictionary returns (use structured Pydantic models)

## Migration Checklist

- [ ] Update imports to use new module structure
- [ ] Replace old tool names with new ones
- [ ] Update result parsing code to handle new format
- [ ] Add authentication flow for Bilibili if using Bilibili search
- [ ] Test with new unified search tool
- [ ] Update error handling to catch new exception types

## Support

For issues or questions:
- Check the quickstart guide: `quickstart.md`
- Review API contracts: `contracts/tool-contracts.md`
- Examine data models: `data-model.md`
