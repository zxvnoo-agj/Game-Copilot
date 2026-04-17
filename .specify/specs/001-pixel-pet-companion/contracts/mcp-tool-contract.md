# MCP Tool Contracts: Backend ↔ MCP Tools Integration

**Version**: 1.0.0  
**Date**: 2026-04-04  
**Protocol**: MCP (Model Context Protocol)

## Overview

This document defines the contract between the Game-Copilot backend (LangChain + LangGraph Agent) and MCP tools. All browser automation, file operations, and system-level operations are delegated to MCP tools to avoid reinventing existing solutions.

## MCP Tools Inventory

| Tool | Purpose | Integration Type |
|------|---------|------------------|
| **playwright-mcp** | Browser automation for guide search | HTTP/WebSocket |
| **file-mcp** | File system operations (diary storage, configs) | Local socket |
| **system-mcp** | OS-level operations (app launch, process management) | Local socket |
| **clipboard-mcp** | Clipboard read/write (QR code sharing) | Local socket |

---

## Tool 1: playwright-mcp

**Purpose**: Browser automation for searching Bilibili/NGA/Zhihu and extracting video URLs.

### Operations

#### 1.1 search_bilibili

**Input**:
```typescript
{
  query: string;
  maxResults?: number;  // Default: 5
  filter?: {
    duration?: "short" | "medium" | "long";
    uploadDate?: "day" | "week" | "month" | "year";
  };
}
```

**Output**:
```typescript
{
  success: boolean;
  results: Array<{
    title: string;
    url: string;
    author: string;
    views: number;
    duration: string;
    uploadDate: string;
    thumbnail: string;
  }>;
  error?: string;
}
```

#### 1.2 search_nga

**Input**:
```typescript
{
  query: string;
  forum?: string;     // Optional forum filter
  maxResults?: number;
}
```

**Output**:
```typescript
{
  success: boolean;
  results: Array<{
    title: string;
    url: string;
    author: string;
    replies: number;
    lastPost: string;
    snippet: string;
  }>;
  error?: string;
}
```

#### 1.3 search_zhihu

**Input**:
```typescript
{
  query: string;
  filter?: {
    type: "question" | "article" | "answer";
  };
  maxResults?: number;
}
```

**Output**:
```typescript
{
  success: boolean;
  results: Array<{
    title: string;
    url: string;
    author?: string;
    upvotes?: number;
    snippet: string;
  }>;
  error?: string;
}
```

#### 1.4 extract_video_url

**Purpose**: Extract actual video URL from Bilibili/NGA page (for secondary monitor output).

**Input**:
```typescript
{
  pageUrl: string;
}
```

**Output**:
```typescript
{
  success: boolean;
  videoUrl?: string;    // Direct video URL or embedded player URL
  title?: string;
  error?: string;
}
```

### Usage Example (LangChain)

```python
from langchain_mcp import MCPToolkit

# Initialize playwright-mcp
playwright_tools = MCPToolkit(endpoint="http://localhost:8080/mcp/playwright")

# Use in agent
search_tool = playwright_tools.get_tool("search_bilibili")
results = await search_tool.ainvoke({
    "query": " Elden Ring DLC 宝箱位置",
    "maxResults": 5
})
```

---

## Tool 2: file-mcp

**Purpose**: File system operations for diary storage, config management, and temporary file handling.

### Operations

#### 2.1 write_file

**Input**:
```typescript
{
  path: string;       // File path (absolute or relative to workspace)
  content: string;    // File content
  encoding?: string;  // Default: "utf-8"
  overwrite?: boolean; // Default: false
}
```

**Output**:
```typescript
{
  success: boolean;
  path?: string;      // Absolute path if successful
  error?: string;
}
```

#### 2.2 read_file

**Input**:
```typescript
{
  path: string;
  encoding?: string;
}
```

**Output**:
```typescript
{
  success: boolean;
  content?: string;
  error?: string;
}
```

#### 2.3 list_files

**Input**:
```typescript
{
  directory: string;
  pattern?: string;   // Glob pattern (e.g., "*.md")
  recursive?: boolean;
}
```

**Output**:
```typescript
{
  success: boolean;
  files?: Array<{
    name: string;
    path: string;
    size: number;
    modifiedAt: string;
  }>;
  error?: string;
}
```

#### 2.4 search_files

**Purpose**: Search for diary entries by content.

**Input**:
```typescript
{
  directory: string;
  query: string;      // Search query
  maxResults?: number;
}
```

**Output**:
```typescript
{
  success: boolean;
  results?: Array<{
    path: string;
    snippet: string;
    relevanceScore: number;
  }>;
  error?: string;
}
```

### Usage Example (Daily Diary)

```python
from langchain_mcp import MCPToolkit

# Initialize file-mcp
file_tools = MCPToolkit(endpoint="\\\\.\\pipe\\file-mcp")

# Write daily diary
diary_md = "# Daily Diary - 2026-04-04\n\n..."
await file_tools.get_tool("write_file").ainvoke({
    "path": "diaries/2026-04-04.md",
    "content": diary_md,
    "overwrite": True
})
```

---

## Tool 3: system-mcp

**Purpose**: OS-level operations for game launcher automation and process management.

### Operations

#### 3.1 launch_app

**Input**:
```typescript
{
  path: string;       // Application path or executable name
  args?: string[];    // Command-line arguments
  workingDir?: string;
  waitForExit?: boolean;
}
```

**Output**:
```typescript
{
  success: boolean;
  pid?: number;       // Process ID
  error?: string;
}
```

#### 3.2 launch_steam_game

**Input**:
```typescript
{
  appId: string;      // Steam App ID (e.g., "1091500" for Cyberpunk 2077)
}
```

**Output**:
```typescript
{
  success: boolean;
  pid?: number;
  error?: string;
}
```

#### 3.3 run_script

**Input**:
```typescript
{
  path: string;       // Script path (.ps1, .bat, .sh)
  args?: string[];
  shell?: "powershell" | "cmd" | "bash";
}
```

**Output**:
```typescript
{
  success: boolean;
  output?: string;    // Script stdout
  exitCode?: number;
  error?: string;
}
```

#### 3.4 kill_process

**Input**:
```typescript
{
  pid: number;        // Process ID
  force?: boolean;    // Force kill (default: false)
}
```

**Output**:
```typescript
{
  success: boolean;
  error?: string;
}
```

### Usage Example (Launch Chain)

```python
from langchain_mcp import MCPToolkit

# Initialize system-mcp
system_tools = MCPToolkit(endpoint="\\\\.\\pipe\\system-mcp")

# Execute launch chain
await system_tools.get_tool("launch_app").ainvoke({
    "path": "accelerator.exe",
    "waitForExit": False
})
await asyncio.sleep(5)

await system_tools.get_tool("launch_steam_game").ainvoke({
    "appId": "1091500"
})

await system_tools.get_tool("run_script").ainvoke({
    "path": "scripts/performance_optimize.ps1",
    "shell": "powershell"
})
```

---

## Tool 4: clipboard-mcp

**Purpose**: Clipboard operations for QR code sharing and cross-device workflows.

### Operations

#### 4.1 write_text

**Input**:
```typescript
{
  text: string;
}
```

**Output**:
```typescript
{
  success: boolean;
  error?: string;
}
```

#### 4.2 read_text

**Input**: None

**Output**:
```typescript
{
  success: boolean;
  text?: string;
  error?: string;
}
```

#### 4.3 write_image

**Purpose**: Copy QR code image to clipboard.

**Input**:
```typescript
{
  imagePath: string;  // Path to image file
}
```

**Output**:
```typescript
{
  success: boolean;
  error?: string;
}
```

---

## Error Handling

### Common Error Codes

| Code | Description | Recovery |
|------|-------------|----------|
| `TOOL_UNAVAILABLE` | MCP tool server not reachable | Retry with backoff |
| `TIMEOUT` | Operation exceeded timeout limit | Retry or fallback |
| `INVALID_INPUT` | Input schema validation failed | Fix input, don't retry |
| `PERMISSION_DENIED` | OS-level permission issue | Notify user |
| `RESOURCE_NOT_FOUND` | File/path/app not found | Notify user |
| `INTERNAL_ERROR` | MCP tool internal error | Retry or fallback |

### Error Handling Pattern

```python
from langchain_mcp import MCPError

async def execute_with_retry(tool, input_data, max_retries=3):
    for attempt in range(max_retries):
        try:
            return await tool.ainvoke(input_data)
        except MCPError as e:
            if e.code == "INVALID_INPUT":
                # Don't retry invalid input
                raise
            if attempt == max_retries - 1:
                # Last attempt, use fallback
                return await fallback_strategy(tool, input_data)
            await asyncio.sleep(2 ** attempt)  # Exponential backoff
```

---

## Testing Requirements

### Contract Tests (Mandatory)

1. **Tool Discovery Test**: Verify all MCP tools are discoverable
2. **Input Schema Test**: Validate all tool inputs against schema
3. **Output Schema Test**: Validate all tool outputs against schema
4. **Error Handling Test**: Verify all error codes handled gracefully
5. **Timeout Test**: Verify operations timeout correctly

### Integration Tests (Recommended)

1. **Playwright Flow**: search_bilibili → extract_video_url
2. **File Flow**: write_file (diary) → search_files → read_file
3. **System Flow**: launch_app → run_script → kill_process
4. **Clipboard Flow**: write_image (QR code) → verify clipboard

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2026-04-04 | Initial MCP tool contract definition |
