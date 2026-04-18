import sys
from pathlib import Path

# Add src to Python path for relative imports
src_dir = Path(__file__).parent
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from pydantic import BaseModel
from typing import Optional, List

from database.db_manager import get_db_manager
from mcp.browser_manager import get_browser_manager, close_browser_manager
from services.websocket_handler import get_websocket_handler
from services.settings_service import (
    get_settings_service,
    UserSettings,
    SUPPORTED_PROVIDERS,
    DEFAULT_MODELS,
)
from services.guide_search_service import get_guide_search_service
from services.memory_service import get_memory_service
from models.base import AgentState

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

websocket_handler = None


class SettingsUpdateRequest(BaseModel):
    """Request model for updating settings"""

    llm_provider: Optional[str] = None
    llm_api_key: Optional[str] = None
    llm_model: Optional[str] = None
    input_mode: Optional[str] = None


class GuideSearchRequest(BaseModel):
    """Request model for guide search"""

    query: str
    sources: Optional[List[str]] = None
    max_results: Optional[int] = 5


class GuideSearchResponse(BaseModel):
    """Response model for guide search"""

    search_id: str
    query: str
    sources: List[str]
    results: List[dict]
    summary: str
    video_url: Optional[str]
    qr_code_path: Optional[str]
    video_opened: bool
    status: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager - handles startup and shutdown events"""
    global websocket_handler

    # Startup
    logger.info("Starting Game-Copilot backend...")

    try:
        db_manager = get_db_manager()
        db_manager.initialize()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

    try:
        memory_service = get_memory_service()
        cleanup_result = await memory_service.cleanup_expired_memories(max_age_days=7)
        logger.info(f"Memory service initialized, cleaned up {cleanup_result['deleted_sessions']} expired sessions")
    except Exception as e:
        logger.error(f"Failed to initialize memory service: {e}")

    try:
        settings_service = get_settings_service()
        await settings_service.load_settings()
        logger.info("Settings loaded")
    except Exception as e:
        logger.error(f"Failed to load settings: {e}")

    try:
        browser_manager = await get_browser_manager()
        logger.info("Browser manager initialized for search tools")
    except Exception as e:
        logger.error(f"Failed to initialize browser manager: {e}")
        # Don't raise - browser manager is optional for basic functionality

    websocket_handler = get_websocket_handler()
    logger.info("WebSocket handler initialized")

    logger.info("Game-Copilot backend started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Game-Copilot backend...")

    try:
        db_manager = get_db_manager()
        db_manager.close_all()
        logger.info("Database connections closed")
    except Exception as e:
        logger.error(f"Error closing database: {e}")

    try:
        memory_service = get_memory_service()
        stats = memory_service.get_stats()
        logger.info(f"Memory service stats at shutdown: {stats}")
    except Exception as e:
        logger.error(f"Error checking memory service stats: {e}")

    try:
        await close_browser_manager()
        logger.info("Browser manager closed")
    except Exception as e:
        logger.error(f"Error closing browser manager: {e}")

    logger.info("Game-Copilot backend shutdown complete")


app = FastAPI(
    title="Game-Copilot Pixel Pet Backend",
    version="0.1.0",
    description="Backend API for the Pixel Pet Companion",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "0.1.0", "agent_state": AgentState.IDLE.value}


@app.get("/api/settings")
async def get_settings():
    """Get current user settings (API key is masked)"""
    try:
        settings_service = get_settings_service()
        settings = settings_service.get_settings()

        return {
            "llm_provider": settings.llm_provider,
            "llm_api_key": settings.get_masked_api_key(),
            "llm_model": settings.llm_model,
            "language": settings.language,
        }
    except Exception as e:
        logger.error(f"Failed to get settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to load settings")


@app.put("/api/settings")
async def update_settings(request: SettingsUpdateRequest):
    """Update user settings"""
    try:
        settings_service = get_settings_service()

        # Validate provider if provided
        if request.llm_provider is not None:
            if request.llm_provider not in SUPPORTED_PROVIDERS:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid provider. Must be one of: {SUPPORTED_PROVIDERS}",
                )

        # Validate API key if provided
        if request.llm_api_key is not None:
            if not request.llm_api_key.strip():
                raise HTTPException(status_code=400, detail="API key cannot be empty")

            provider = request.llm_provider or settings_service.get_settings().llm_provider
            if provider in ["openai", "anthropic", "dashscope"]:
                if not request.llm_api_key.startswith("sk-"):
                    raise HTTPException(
                        status_code=400, detail="Invalid API key format. Must start with 'sk-'"
                    )

        # Validate model if provided
        if request.llm_model is not None:
            if not request.llm_model.strip():
                raise HTTPException(status_code=400, detail="Model name cannot be empty")

        # Update settings
        settings = settings_service.get_settings()

        if request.llm_provider is not None:
            settings.llm_provider = request.llm_provider
            # If model is empty, use default for new provider
            if not request.llm_model or not request.llm_model.strip():
                settings.llm_model = DEFAULT_MODELS.get(request.llm_provider, "gpt-4o")

        if request.llm_api_key is not None:
            settings.llm_api_key = request.llm_api_key

        if request.llm_model is not None:
            settings.llm_model = request.llm_model

        if request.input_mode is not None:
            settings.input_mode = request.input_mode

        await settings_service.save_settings(settings)

        return {
            "message": "Settings saved successfully",
            "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to update settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to save settings")


@app.websocket("/ws/agent")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for agent communication"""
    if websocket_handler is None:
        await websocket.close(code=1011, reason="Server not initialized")
        return

    await websocket.accept()
    logger.info("WebSocket connection accepted")

    try:
        await websocket_handler.handle_connection(websocket)
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.close(code=1011, reason=str(e))
        except Exception:
            pass


@app.post("/api/search/guide")
async def search_guide(request: GuideSearchRequest):
    """Search for game guides across multiple platforms"""
    try:
        if not request.query.strip():
            raise HTTPException(status_code=400, detail="Search query cannot be empty")

        logger.info(f"API search request: '{request.query}' on {request.sources or ['Bilibili', 'NGA', 'Bing']}")

        guide_search_service = get_guide_search_service()

        search = await guide_search_service.search(
            query=request.query,
            sources=request.sources,
            max_results=request.max_results or 5,
        )

        return {
            "search_id": search.id,
            "query": search.query,
            "sources": search.sources,
            "results": [r.model_dump() for r in search.results],
            "summary": search.summary,
            "video_url": search.video_url,
            "qr_code_path": search.qr_code_path,
            "video_opened": False,  # API doesn't handle video display
            "status": search.status,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Guide search API failed: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8080, reload=False)
