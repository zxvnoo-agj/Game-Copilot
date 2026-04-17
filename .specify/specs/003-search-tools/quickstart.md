# Quick Start Guide: Unified Guide Search System (003)

**Last Updated**: 2026-04-06  
**Prerequisites**: Python 3.11+, bilibili_api credentials (for Bilibili search)

---

## Installation

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

Required packages:
- `langchain>=1.0.0`
- `pydantic>=2.0.0`
- `bilibili-api-python>=16.0.0`
- `playwright>=1.40.0`

### 2. Install Playwright Browsers

```bash
playwright install chromium
```

### 3. Bilibili Authentication (First Time Only)

For Bilibili searches, you need to authenticate once:

```python
from backend.src.mcp.auth.bilibili_auth import BilibiliAuth

auth = BilibiliAuth()
await auth.login_interactive()
# Scan the QR code displayed in your terminal with Bilibili App
```

Credentials are saved to `backend/src/mcp/auth/bili_credential.json` for future use.

---

## Basic Usage

### Single Source Search

#### Search Bilibili

```python
import asyncio
from backend.src.mcp.search_tools import BilibiliSearchTool

async def search_bilibili():
    tool = BilibiliSearchTool()
    
    result = await tool.ainvoke({
        "query": "原神攻略",
        "max_results": 3
    })
    
    print(result)
    # Output: JSON array of VideoResult objects

asyncio.run(search_bilibili())
```

**Sample Output**:
```json
[
  {
    "title": "原神全角色攻略合集",
    "summary": "详细介绍每个角色的培养方案...",
    "url": "https://www.bilibili.com/video/BV1xx411c7mD",
    "source": "bilibili",
    "relevance_score": 0.95,
    "view_count": 520000,
    "duration": "25:30",
    "author": "攻略君",
    "bvid": "BV1xx411c7mD",
    "danmaku_count": 12345
  }
]
```

#### Search NGA

```python
from backend.src.mcp.search_tools import NGASearchTool

async def search_nga():
    tool = NGASearchTool()
    
    result = await tool.ainvoke({
        "query": "魔兽世界职业推荐",
        "max_results": 3
    })
    
    print(result)

asyncio.run(search_nga())
```

#### Search Bing

```python
from backend.src.mcp.search_tools import BingSearchTool

async def search_bing():
    tool = BingSearchTool()
    
    result = await tool.ainvoke({
        "query": "Cyberpunk 2077 walkthrough",
        "max_results": 3
    })
    
    print(result)

asyncio.run(search_bing())
```

---

## Advanced Usage

### Parallel Multi-Source Search

Search all three sources simultaneously:

```python
from backend.src.mcp.search_tools import UnifiedSearchTool

async def unified_search():
    tool = UnifiedSearchTool()
    
    response = await tool.ainvoke({
        "query": "艾尔登法环 boss攻略",
        "max_results": 5,
        "sources": ["bilibili", "nga", "bing"]  # Optional: defaults to all
    })
    
    import json
    data = json.loads(response)
    
    print(f"Query: {data['query']}")
    print(f"Total results: {data['total_results']}")
    print(f"Execution time: {data['execution_time']:.2f}s")
    
    # Access results by source
    for source, results in data['results_by_source'].items():
        print(f"\n{source.upper()} ({len(results)} results):")
        for r in results[:2]:  # Show first 2
            print(f"  - {r['title']}")
            print(f"    {r['url']}")

asyncio.run(unified_search())
```

**Expected Output**:
```
Query: 艾尔登法环 boss攻略
Total results: 15
Execution time: 3.24s

BILIBILI (5 results):
  - 艾尔登法环全Boss无伤打法攻略
    https://www.bilibili.com/video/BV1xx411c7mD
  - 老头环新手必看！所有Boss位置汇总
    https://www.bilibili.com/video/BV1yy411c7mE

NGA (5 results):
  - [攻略] 艾尔登法环全Boss打法心得分享
    https://nga.178.com/read.php?tid=12345678
  ...

BING (5 results):
  - 艾尔登法环攻略 - 游民星空
    https://www.gamersky.com/...
  ...
```

---

## Integration with LangChain Agents

### Setup Agent Tools

```python
from langchain.agents import initialize_agent, Tool
from langchain_openai import ChatOpenAI
from backend.src.mcp.search_tools import (
    BilibiliSearchTool,
    NGASearchTool, 
    BingSearchTool,
    UnifiedSearchTool
)

# Initialize tools
bilibili_tool = BilibiliSearchTool()
nga_tool = NGASearchTool()
bing_tool = BingSearchTool()
unified_tool = UnifiedSearchTool()

# Create LangChain Tool wrappers
tools = [
    Tool(
        name=bilibili_tool.name,
        func=bilibili_tool.run,
        description="Search Bilibili for video game guides. Input: search query string"
    ),
    Tool(
        name=nga_tool.name,
        func=nga_tool.run,
        description="Search NGA forums for game discussions. Input: search query string"
    ),
    Tool(
        name=bing_tool.name,
        func=bing_tool.run,
        description="Search the web via Bing. Input: search query string"
    ),
    Tool(
        name=unified_tool.name,
        func=unified_tool.run,
        description="Search across all sources (Bilibili, NGA, Bing) simultaneously. Input: search query"
    ),
]

# Initialize agent
llm = ChatOpenAI(temperature=0)
agent = initialize_agent(
    tools,
    llm,
    agent="zero-shot-react-description",
    verbose=True
)

# Use the agent
response = agent.run("Find comprehensive guides for Black Myth Wukong boss fights")
print(response)
```

---

## Configuration

### Environment Variables

Create `.env` file in `backend/`:

```env
# Optional: Custom credential path
BILIBILI_CREDENTIAL_PATH=./custom/path/credentials.json

# Optional: Search timeout (seconds)
SEARCH_TIMEOUT=10

# Optional: Rate limit delay (seconds between requests)
RATE_LIMIT_DELAY=1

# Optional: Default max results
DEFAULT_MAX_RESULTS=5
```

### Tool Configuration

```python
from backend.src.mcp.search_tools import BilibiliSearchTool

# Custom configuration
tool = BilibiliSearchTool(
    timeout=15,  # seconds
    max_results=10,
    rate_limit_delay=2  # seconds between requests
)
```

---

## Error Handling

### Handle Authentication Errors

```python
from backend.src.mcp.search_tools import BilibiliSearchTool
from backend.src.mcp.auth.bilibili_auth import AuthenticationError

async def safe_search():
    tool = BilibiliSearchTool()
    
    try:
        result = await tool.ainvoke({"query": "原神攻略"})
        return result
    except AuthenticationError:
        print("Please login to Bilibili first:")
        from backend.src.mcp.auth.bilibili_auth import BilibiliAuth
        auth = BilibiliAuth()
        await auth.login_interactive()
        # Retry search
        result = await tool.ainvoke({"query": "原神攻略"})
        return result

asyncio.run(safe_search())
```

### Handle Rate Limiting

```python
from backend.src.mcp.exceptions import RateLimitError

async def search_with_retry():
    tool = BilibiliSearchTool()
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            result = await tool.ainvoke({"query": "攻略"})
            return result
        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5  # Exponential backoff
                print(f"Rate limited. Waiting {wait_time}s...")
                await asyncio.sleep(wait_time)
            else:
                raise

asyncio.run(search_with_retry())
```

### Handle Partial Failures (Unified Search)

```python
async def handle_partial_failure():
    tool = UnifiedSearchTool()
    
    result = await tool.ainvoke({"query": "游戏攻略"})
    data = json.loads(result)
    
    if data.get("partial_failure"):
        failed_sources = data["partial_failure"]
        print(f"Warning: Failed to search: {', '.join(failed_sources)}")
        print(f"Returning results from available sources only.")
    
    return data

asyncio.run(handle_partial_failure())
```

---

## Testing

### Run Tests

```bash
cd backend
pytest tests/mcp/ -v
```

### Manual Testing

```python
# Quick test script
import asyncio
from backend.src.mcp.search_tools import UnifiedSearchTool

async def test():
    tool = UnifiedSearchTool()
    result = await tool.ainvoke({"query": "test query", "max_results": 2})
    print(result)

asyncio.run(test())
```

---

## Troubleshooting

### Bilibili Login Issues

**Problem**: QR code not displaying  
**Solution**: Check terminal supports image display, or look for `qrcode_login.png` in `backend/src/mcp/auth/`

**Problem**: Login expires quickly  
**Solution**: Credentials should persist. Check file permissions on `bili_credential.json`

### Playwright Issues

**Problem**: Browser not found  
**Solution**: Run `playwright install chromium`

**Problem**: Timeout errors  
**Solution**: Increase timeout in tool config or check internet connection

### Search Returns Empty Results

**Problem**: No results for valid query  
**Solution**: 
- Check internet connection
- Verify credentials (Bilibili)
- Try different search terms
- Check logs for errors: `logging.basicConfig(level=logging.DEBUG)`

---

## Next Steps

- Read full API documentation in [contracts/tool-contracts.md](./contracts/tool-contracts.md)
- Review data models in [data-model.md](../data-model.md)
- See implementation details in [research.md](../research.md)
