# Data Model: Unified Guide Search System (003)

**Date**: 2026-04-06  
**Spec Reference**: `.specify/specs/003-search-tools/spec.md`

---

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    UnifiedSearchResponse                        │
├─────────────────────────────────────────────────────────────────┤
│ query: str                                                      │
│ results_by_source: Dict[str, List[SearchResult]]                │
│ total_results: int                                              │
│ execution_time: float                                           │
│ partial_failure: Optional[List[str]]                            │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  SearchResult   │ (abstract base)
                    ├─────────────────┤
                    │ title: str      │
                    │ summary: str    │
                    │ url: str        │
                    │ source: str     │
                    │ relevance_score │
                    └─────────────────┘
                            │
            ┌───────────────┼───────────────┐
            ▼               ▼               ▼
   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
   │VideoResult  │  │ForumPostResult│  │WebPageResult│
   ├─────────────┤  ├─────────────┤  ├─────────────┤
   │view_count   │  │reply_count  │  │domain       │
   │duration     │  │author       │  │             │
   │author       │  │             │  │             │
   └─────────────┘  └─────────────┘  └─────────────┘
```

---

## Core Entities

### SearchResult (Base Model)

**Purpose**: Abstract base class for all search results

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `title` | `str` | ✅ | Result title (video title, post title, page title) |
| `summary` | `str` | ✅ | Brief description or excerpt (max 500 chars) |
| `url` | `HttpUrl` | ✅ | Direct link to the result |
| `source` | `Literal["bilibili", "nga", "bing"]` | ✅ | Source identifier |
| `relevance_score` | `float` | ❌ | Relevance ranking (0.0-1.0), defaults to 0.0 |

**Validation Rules**:
- `title`: Max 200 characters, non-empty
- `summary`: Max 500 characters
- `url`: Must be valid HTTP/HTTPS URL
- `source`: Must be one of the defined literals
- `relevance_score`: Must be between 0.0 and 1.0

---

### VideoResult

**Purpose**: Bilibili video search result

**Inherits**: `SearchResult`

**Additional Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `view_count` | `int` | ❌ | Number of video views |
| `duration` | `str` | ❌ | Video duration (e.g., "15:32", "1:23:45") |
| `author` | `str` | ❌ | Video uploader name |
| `bvid` | `str` | ❌ | Bilibili video ID (e.g., "BV1xx411c7mD") |
| `danmaku_count` | `int` | ❌ | Number of danmaku (bullet comments) |

**Validation Rules**:
- `view_count`: Non-negative integer
- `duration`: Format should match "MM:SS" or "H:MM:SS"
- `bvid`: Must start with "BV" followed by alphanumeric characters

**Example**:
```json
{
  "title": "原神攻略：深渊12层满星打法",
  "summary": "详细讲解深渊12层的角色搭配和输出手法，包含实战演示...",
  "url": "https://www.bilibili.com/video/BV1xx411c7mD",
  "source": "bilibili",
  "relevance_score": 0.95,
  "view_count": 152340,
  "duration": "18:42",
  "author": "攻略大师",
  "bvid": "BV1xx411c7mD",
  "danmaku_count": 3421
}
```

---

### ForumPostResult

**Purpose**: NGA forum post search result

**Inherits**: `SearchResult`

**Additional Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `reply_count` | `int` | ❌ | Number of replies in the thread |
| `author` | `str` | ❌ | Original poster username |
| `tid` | `int` | ❌ | NGA thread ID |

**Validation Rules**:
- `reply_count`: Non-negative integer
- `tid`: Positive integer

**Example**:
```json
{
  "title": "[攻略] 艾尔登法环全Boss打法心得",
  "summary": "本帖整理了所有主线Boss和隐藏Boss的打法攻略，包括装备推荐和技能释放时机...",
  "url": "https://nga.178.com/read.php?tid=12345678",
  "source": "nga",
  "relevance_score": 0.92,
  "reply_count": 256,
  "author": "褪色者",
  "tid": 12345678
}
```

---

### WebPageResult

**Purpose**: Bing web search result

**Inherits**: `SearchResult`

**Additional Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `domain` | `str` | ❌ | Source domain (e.g., "gamersky.com") |

**Validation Rules**:
- `domain`: Valid domain name format

**Example**:
```json
{
  "title": "赛博朋克2077全任务攻略 | 游民星空",
  "summary": "游民星空为您提供赛博朋克2077全主线任务、支线任务攻略，包含图文流程和视频解说...",
  "url": "https://www.gamersky.com/handbook/202012/1356789.shtml",
  "source": "bing",
  "relevance_score": 0.88,
  "domain": "gamersky.com"
}
```

---

## Aggregate Entities

### UnifiedSearchResponse

**Purpose**: Container for parallel search results from all sources

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | `str` | ✅ | Original search query |
| `results_by_source` | `Dict[str, List[SearchResult]]` | ✅ | Results grouped by source |
| `total_results` | `int` | ✅ | Total count across all sources |
| `execution_time` | `float` | ✅ | Time taken in seconds |
| `partial_failure` | `Optional[List[str]]` | ❌ | List of failed sources |
| `timestamp` | `datetime` | ✅ | Response timestamp |

**Validation Rules**:
- `results_by_source`: Keys must be valid source names ("bilibili", "nga", "bing")
- `total_results`: Sum of all result counts
- `execution_time`: Positive float

**Example**:
```json
{
  "query": "艾尔登法环攻略",
  "results_by_source": {
    "bilibili": [...],
    "nga": [...],
    "bing": [...]
  },
  "total_results": 15,
  "execution_time": 3.24,
  "partial_failure": null,
  "timestamp": "2026-04-06T10:30:00Z"
}
```

---

### SearchInput

**Purpose**: Input parameters for search tools

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `query` | `str` | ✅ | Search query string |
| `max_results` | `int` | ❌ | Maximum results to return (default: 5, max: 20) |

**Validation Rules**:
- `query`: Non-empty, max 500 characters, sanitized
- `max_results`: Integer between 1 and 20

---

## Authentication Entities

### AuthRequiredPayload

**Purpose**: WebSocket message payload when Bilibili authentication is required

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `Literal["bilibili"]` | ✅ | Authentication provider (only Bilibili for now) |
| `qrcode_data` | `str` | ✅ | Base64 encoded PNG image of QR code |
| `qrcode_terminal` | `str` | ✅ | ASCII art representation for terminal display |
| `expires_at` | `datetime` | ✅ | ISO 8601 timestamp when QR code expires (180 seconds) |
| `message` | `str` | ✅ | Human-readable instruction |

**Example**:
```json
{
  "provider": "bilibili",
  "qrcode_data": "iVBORw0KGgoAAAANSUhEUgAA...",
  "qrcode_terminal": "███████...",
  "expires_at": "2026-04-11T10:35:00Z",
  "message": "Please scan the QR code with Bilibili App (valid for 180 seconds)"
}
```

---

### AuthStatusPayload

**Purpose**: WebSocket message payload for authentication status updates

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `Literal["bilibili"]` | ✅ | Authentication provider |
| `status` | `Literal["pending", "scanning", "confirming", "timeout", "done", "error"]` | ✅ | Current auth status |
| `message` | `str` | ✅ | Status message for user |
| `next_step` | `str` | ❌ | Instructions for next user action |

**Status Values**:

| Status | Description | Message Example |
|--------|-------------|-----------------|
| `pending` | QR code generated, waiting for scan | "Please scan the QR code with Bilibili App" |
| `scanning` | QR scanned, waiting for confirmation | "QR code scanned, waiting for confirmation..." |
| `confirming` | User confirmed, processing | "Processing login..." |
| `timeout` | QR code expired | "QR code expired. Please try again." |
| `done` | Authentication successful | "Login successful!" |
| `error` | Authentication failed | "Login failed. Please try again." |

**Example**:
```json
{
  "provider": "bilibili",
  "status": "scanning",
  "message": "QR code scanned, waiting for user confirmation...",
  "next_step": "Please confirm login in the Bilibili App"
}
```

---

### AuthSuccessPayload

**Purpose**: WebSocket message payload when authentication succeeds

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `Literal["bilibili"]` | ✅ | Authentication provider |
| `message` | `str` | ✅ | Success message |
| `auto_retry` | `bool` | ✅ | Whether system will auto-retry original search |
| `original_query` | `str` | ❌ | Original search query (if auto_retry is true) |

**Example**:
```json
{
  "provider": "bilibili",
  "message": "Login successful! Credentials saved.",
  "auto_retry": true,
  "original_query": "原神攻略"
}
```

---

### AuthErrorPayload

**Purpose**: WebSocket message payload when authentication fails

**Fields**:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `Literal["bilibili"]` | ✅ | Authentication provider |
| `error` | `Literal["timeout", "cancelled", "network", "unknown"]` | ✅ | Error type |
| `message` | `str` | ✅ | Error message |
| `retryable` | `bool` | ✅ | Whether user can retry the auth flow |

**Error Types**:

| Error | Description | Retryable |
|-------|-------------|-----------|
| `timeout` | QR code expired before completion | ✅ Yes |
| `cancelled` | User cancelled login in Bilibili App | ✅ Yes |
| `network` | Network error during login process | ✅ Yes |
| `unknown` | Unexpected error | ⚠️ Maybe |

**Example**:
```json
{
  "provider": "bilibili",
  "error": "timeout",
  "message": "QR code expired. Please try again.",
  "retryable": true
}
```

---

## Tool Input Schemas

### BilibiliSearchInput

Extends `SearchInput` with no additional fields.

**Validation**:
- Sanitize query for Bilibili search (remove special characters that might break search)
- Maximum 100 characters for Bilibili search queries

### NGASearchInput

Extends `SearchInput` with no additional fields.

**Validation**:
- Sanitize query for URL encoding
- NGA has no specific length limits

### BingSearchInput

Extends `SearchInput` with no additional fields.

**Validation**:
- Standard web search query validation
- Support for quoted phrases

---

## Relationships

```
SearchTool (abstract)
    │
    ├── BilibiliSearchTool
    │   └── produces: List[VideoResult]
    │
    ├── NGASearchTool
    │   └── produces: List[ForumPostResult]
    │
    └── BingSearchTool
        └── produces: List[WebPageResult]

ParallelSearchOrchestrator
    ├── uses: BilibiliSearchTool
    ├── uses: NGASearchTool
    ├── uses: BingSearchTool
    └── produces: UnifiedSearchResponse
```

---

## State Transitions

Not applicable - search operations are stateless.

---

## Constraints Summary

1. **Result Limits**: Maximum 20 results per source, default 5
2. **Query Length**: Max 500 characters (general), 100 for Bilibili
3. **URL Validation**: All URLs must be valid HTTP/HTTPS
4. **Source Integrity**: Results must have valid source identifiers
5. **No Persistence**: All results are ephemeral, no database storage
6. **Timeout**: Individual searches timeout after 10 seconds
7. **Rate Limiting**: Minimum 1 second between requests to same source

---

## Pydantic Model Definitions

```python
from pydantic import BaseModel, Field, HttpUrl
from typing import Literal, Optional, List, Dict
from datetime import datetime

class SearchResult(BaseModel):
    """Base search result model"""
    title: str = Field(..., max_length=200, description="Result title")
    summary: str = Field(..., max_length=500, description="Brief description")
    url: HttpUrl = Field(..., description="Direct link to result")
    source: Literal["bilibili", "nga", "bing"] = Field(..., description="Source identifier")
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Relevance ranking")

class VideoResult(SearchResult):
    """Bilibili video search result"""
    view_count: int = Field(default=0, ge=0, description="Number of views")
    duration: str = Field(default="", description="Video duration (MM:SS or H:MM:SS)")
    author: str = Field(default="", description="Video uploader")
    bvid: str = Field(default="", description="Bilibili video ID")
    danmaku_count: int = Field(default=0, ge=0, description="Number of danmaku")

class ForumPostResult(SearchResult):
    """NGA forum post search result"""
    reply_count: int = Field(default=0, ge=0, description="Number of replies")
    author: str = Field(default="", description="Original poster")
    tid: int = Field(default=0, gt=0, description="NGA thread ID")

class WebPageResult(SearchResult):
    """Bing web search result"""
    domain: str = Field(default="", description="Source domain")

class UnifiedSearchResponse(BaseModel):
    """Container for parallel search results"""
    query: str = Field(..., description="Original search query")
    results_by_source: Dict[str, List[SearchResult]] = Field(..., description="Results by source")
    total_results: int = Field(..., ge=0, description="Total result count")
    execution_time: float = Field(..., gt=0, description="Execution time in seconds")
    partial_failure: Optional[List[str]] = Field(default=None, description="Failed sources")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Response timestamp")

class SearchInput(BaseModel):
    """Base input for search tools"""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    max_results: int = Field(default=5, ge=1, le=20, description="Maximum results to return")

# Authentication Models

class AuthRequiredPayload(BaseModel):
    """Payload for AUTH_REQUIRED WebSocket message"""
    provider: Literal["bilibili"] = Field(..., description="Authentication provider")
    qrcode_data: str = Field(..., description="Base64 encoded QR code image")
    qrcode_terminal: str = Field(..., description="ASCII art representation")
    expires_at: datetime = Field(..., description="QR code expiration time")
    message: str = Field(..., description="Instruction message")

class AuthStatusPayload(BaseModel):
    """Payload for AUTH_STATUS WebSocket message"""
    provider: Literal["bilibili"] = Field(..., description="Authentication provider")
    status: Literal["pending", "scanning", "confirming", "timeout", "done", "error"] = Field(..., description="Auth status")
    message: str = Field(..., description="Human-readable status message")
    next_step: Optional[str] = Field(default=None, description="Next action for user")

class AuthSuccessPayload(BaseModel):
    """Payload for AUTH_SUCCESS WebSocket message"""
    provider: Literal["bilibili"] = Field(..., description="Authentication provider")
    message: str = Field(..., description="Success message")
    auto_retry: bool = Field(default=True, description="Whether to auto-retry search")
    original_query: Optional[str] = Field(default=None, description="Original search query to retry")

class AuthErrorPayload(BaseModel):
    """Payload for AUTH_ERROR WebSocket message"""
    provider: Literal["bilibili"] = Field(..., description="Authentication provider")
    error: Literal["timeout", "cancelled", "network", "unknown"] = Field(..., description="Error type")
    message: str = Field(..., description="Error message")
    retryable: bool = Field(default=True, description="Whether user can retry")
```
