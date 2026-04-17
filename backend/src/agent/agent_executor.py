import logging
import uuid
from datetime import datetime
from typing import Literal

from langgraph.graph import END, START, StateGraph

from agent.agent_state import AgentGraphState, Message, create_initial_state
from models.base import AgentState
from services.context_service import get_context_service
from services.guide_search_service import get_guide_search_service

logger = logging.getLogger(__name__)


class AgentExecutor:
    """LangGraph 1.0 based agent executor with state machine and memory"""

    def __init__(self):
        self.graph = self._build_graph()
        self.current_state = create_initial_state()
        self.context_service = get_context_service()
        # TODO: Replace with MemoryService (004-sqlite-memory-redesign)
        # self.memory_service = get_memory_service()
        self.guide_search_service = get_guide_search_service()

    def _build_graph(self):
        """Build the LangGraph 1.0 state machine"""
        workflow = StateGraph(AgentGraphState)

        workflow.add_node("idle", self.idle_node)
        workflow.add_node("listening", self.listening_node)
        workflow.add_node("processing", self.processing_node)
        workflow.add_node("guide_searching", self.guide_searching_node)
        workflow.add_node("responding", self.responding_node)
        workflow.add_node("error", self.error_node)

        workflow.add_edge(START, "idle")

        workflow.add_conditional_edges(
            "idle",
            self.route_from_idle,
            {
                "listening": "listening",
                "error": "error",
                "end": END,
            },
        )

        workflow.add_conditional_edges(
            "listening",
            self.route_from_listening,
            {
                "processing": "processing",
                "error": "error",
                "idle": "idle",
            },
        )

        workflow.add_conditional_edges(
            "processing",
            self.route_from_processing,
            {
                "guide_searching": "guide_searching",
                "responding": "responding",
                "error": "error",
            },
        )

        workflow.add_conditional_edges(
            "guide_searching",
            self.route_from_guide_searching,
            {
                "responding": "responding",
                "error": "error",
            },
        )

        workflow.add_conditional_edges(
            "responding",
            self.route_from_responding,
            {
                "idle": "idle",
                "error": "error",
            },
        )

        workflow.add_conditional_edges(
            "error",
            self.route_from_error,
            {
                "idle": "idle",
                "end": END,
            },
        )

        return workflow.compile()

    def _detect_guide_search_intent(self, text: str) -> tuple[bool, str]:
        """Detect if user is asking for game guide/search

        Returns:
            (is_guide_search, query) tuple
        """
        import re

        # Common guide search keywords in Chinese
        guide_keywords = [
            "攻略",
            "打法",
            "怎么打",
            "怎么过",
            "教程",
            "指南",
            "boss",
            "关卡",
            "副本",
            "装备",
            "技能",
            "天赋",
            "wiki",
            "攻略视频",
            "视频攻略",
        ]

        text_lower = text.lower()

        # Check for guide search intent
        has_guide_keyword = any(keyword in text_lower for keyword in guide_keywords)

        # Check for question patterns
        question_patterns = [
            r"怎么打(.+)",
            r"(.+)攻略",
            r"(.+)怎么过",
            r"求(.+)攻略",
            r"搜索(.+)",
            r"查一下(.+)",
        ]

        extracted_query = ""
        for pattern in question_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted_query = match.group(1).strip()
                break

        # If no pattern matched but has guide keyword, use the whole text as query
        if has_guide_keyword and not extracted_query:
            extracted_query = text

        return has_guide_keyword, extracted_query

    def _retrieve_memory_context(self, query: str, session_id: str) -> str:
        """Retrieve relevant memory context for the query with token-aware truncation.

        Args:
            query: The current user query
            session_id: Current session ID for short-term context retrieval

        Returns:
            Formatted memory context string, truncated if too long
        """
        try:
            # Get short-term context
            short_term = self.context_service.get_recent_context(
                session_id=session_id, count=5
            )

            # Get long-term memory from MemoryService
            long_term = ""
            try:
                from services.memory_service import get_memory_service

                memory_service = get_memory_service()
                import asyncio

                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                results = loop.run_until_complete(
                    memory_service.search_memories(query, top_k=3)
                )
                loop.close()

                if results:
                    long_term_lines = ["## Relevant Past Memories"]
                    for i, result in enumerate(results, 1):
                        long_term_lines.append(
                            f"[{i}] {result.chunk.chunk_text[:200]}"
                        )
                    long_term = "\n".join(long_term_lines)
            except Exception as e:
                logger.debug(f"Long-term memory retrieval failed: {e}")

            context_parts = []
            if long_term:
                context_parts.append(long_term)
            if short_term:
                context_parts.append("## Recent Conversation")
                context_parts.append(short_term)

            if not context_parts:
                return ""

            memory_context = "\n\n".join(context_parts)

            # Token-aware truncation: limit to ~2000 chars (~500-800 tokens)
            # This is a rough estimate; for production, use tiktoken or similar
            max_memory_chars = 2000
            if len(memory_context) > max_memory_chars:
                # Truncate but keep structure
                logger.warning(
                    f"Memory context too long ({len(memory_context)} chars), "
                    f"truncating to {max_memory_chars}"
                )
                memory_context = memory_context[:max_memory_chars]
                memory_context += "\n...[memory truncated]"

            return memory_context
        except Exception as e:
            logger.error(f"Failed to retrieve memory context: {e}")
            return ""

    def _store_exchange(self, session_id: str, player_input: str, pet_response: str) -> None:
        """Store conversation exchange to memory"""
        try:
            self.context_service.add_exchange(player_input, pet_response, session_id)
            logger.debug(f"Stored exchange to context: session={session_id}")
        except Exception as e:
            logger.error(f"Failed to store exchange: {e}")

    def route_from_idle(self, state: AgentGraphState) -> Literal["listening", "error", "end"]:
        """Route from idle state"""
        if state.get("error"):
            return "error"
        # If already processed (has response), end the workflow
        if state.get("llm_response") or state.get("guide_search_result"):
            return "end"
        if state.get("session_id"):
            return "listening"
        return "end"

    def route_from_listening(
        self, state: AgentGraphState
    ) -> Literal["processing", "error", "idle"]:
        """Route from listening state"""
        if state.get("transcription"):
            return "processing"
        if state.get("error"):
            return "error"
        return "idle"

    def route_from_processing(
        self, state: AgentGraphState
    ) -> Literal["guide_searching", "responding", "error"]:
        """Route from processing state - detect guide search intent"""
        if state.get("error"):
            return "error"

        # Check if guide search is requested
        is_guide_search = state.get("is_guide_search", False)
        if is_guide_search:
            return "guide_searching"

        if state.get("llm_response"):
            return "responding"
        return "error"

    def route_from_guide_searching(self, state: AgentGraphState) -> Literal["responding", "error"]:
        """Route from guide searching state"""
        if state.get("error"):
            return "error"
        return "responding"

    def route_from_responding(self, state: AgentGraphState) -> Literal["idle", "error"]:
        """Route from responding state"""
        if state.get("error"):
            return "error"
        return "idle"

    def route_from_error(self, state: AgentGraphState) -> Literal["idle", "end"]:
        """Route from error state"""
        return "idle"

    async def idle_node(self, state: AgentGraphState) -> dict:
        """Idle state handler"""
        logger.debug("Agent entering idle state")
        return {"current_state": AgentState.IDLE}

    async def listening_node(self, state: AgentGraphState) -> dict:
        """Listening state handler - ASR transcription"""
        logger.debug("Agent in listening state")
        return {"current_state": AgentState.LISTENING}

    async def processing_node(self, state: AgentGraphState) -> dict:
        """Processing state handler - LLM inference with memory context and intent detection"""
        logger.debug("Agent in processing state with memory retrieval and intent detection")

        transcription = state.get("transcription", "")

        if not transcription:
            return {"error": "No transcription available", "current_state": AgentState.ERROR}

        # Detect guide search intent
        is_guide_search, search_query = self._detect_guide_search_intent(transcription)

        if is_guide_search and search_query:
            logger.info(f"Detected guide search intent: '{search_query}'")
            return {
                "is_guide_search": True,
                "search_query": search_query,
                "current_state": AgentState.PROCESSING,
            }

        # Normal conversation flow
        session_id = state.get("session_id", "")
        memory_context = self._retrieve_memory_context(transcription, session_id)
        if memory_context:
            logger.info("Retrieved memory context for processing")

        # Create message with memory context if available
        content = transcription
        if memory_context:
            content = f"{memory_context}\n\nCurrent query: {transcription}"

        new_message = Message(
            role="user",
            content=content,
            timestamp=datetime.now().timestamp(),
            metadata={
                "has_memory_context": bool(memory_context),
            },
        )

        return {
            "messages": state.get("messages", []) + [new_message],
            "current_state": AgentState.PROCESSING,
        }

    async def guide_searching_node(self, state: AgentGraphState) -> dict:
        """Guide searching state handler - execute guide search"""
        logger.debug("Agent in guide searching state")

        search_query = state.get("search_query", "")

        if not search_query:
            return {
                "error": "No search query available",
                "current_state": AgentState.ERROR,
            }

        try:
            # Execute guide search - use new source names
            search = await self.guide_search_service.search(
                query=search_query,
                sources=["Bilibili", "NGA", "Bing"],
                max_results=5,
            )

            if search.status == "completed":
                # Format search results as response - no summary, direct links
                response_parts = [f"🔍 找到 {len(search.results)} 个相关攻略（按相关度排序）：\n"]

                # Add video result first if available
                video_result = None
                other_results = []
                for result in search.results:
                    if result.source == "Bilibili" and not video_result:
                        video_result = result
                    else:
                        other_results.append(result)

                if video_result:
                    response_parts.append("📺 视频攻略：")
                    response_parts.append(f"   {video_result.title}")
                    response_parts.append(f"   {video_result.url}")
                    if video_result.snippet:
                        response_parts.append(f"   {video_result.snippet}")
                    response_parts.append("")

                # Add other results
                if other_results:
                    response_parts.append("📚 相关攻略：")
                    for i, result in enumerate(other_results, 1):
                        response_parts.append(f"{i}. {result.title}")
                        response_parts.append(f"   {result.url}")
                        if result.snippet:
                            response_parts.append(f"   {result.snippet}")
                        response_parts.append("")

                llm_response = "\n".join(response_parts)
            else:
                llm_response = f"抱歉，搜索'{search_query}'时出现了问题。"

            return {
                "llm_response": llm_response,
                "guide_search_result": search.to_dict(),
                "current_state": AgentState.PROCESSING,
            }

        except Exception as e:
            logger.error(f"Guide search failed: {e}")
            return {
                "error": f"Guide search failed: {e}",
                "current_state": AgentState.ERROR,
            }

    async def responding_node(self, state: AgentGraphState) -> dict:
        """Responding state handler - deliver response and store to memory"""
        logger.debug("Agent in responding state")

        llm_response = state.get("llm_response", "")
        transcription = state.get("transcription", "")
        session_id = state.get("session_id", "")

        if llm_response:
            # Store exchange to memory
            if transcription and session_id:
                self._store_exchange(session_id, transcription, llm_response)

            new_message = Message(
                role="assistant",
                content=llm_response,
                timestamp=datetime.now().timestamp(),
                metadata={},
            )
            return {
                "messages": state.get("messages", []) + [new_message],
                "current_state": AgentState.RESPONDING,
            }

        return {"current_state": AgentState.RESPONDING}

    async def error_node(self, state: AgentGraphState) -> dict:
        """Error state handler"""
        error = state.get("error", "Unknown error")
        logger.error(f"Agent in error state: {error}")
        return {"current_state": AgentState.ERROR}

    async def execute(self, action: str, payload: dict) -> AgentGraphState:
        """Execute the agent with an action"""
        if action == "start_session":
            self.current_state["session_id"] = str(uuid.uuid4())
            self.current_state["current_state"] = AgentState.LISTENING
        elif action == "transcription_ready":
            self.current_state["transcription"] = payload.get("text", "")
            self.current_state["current_state"] = AgentState.PROCESSING
        elif action == "response_ready":
            self.current_state["llm_response"] = payload.get("text", "")
            self.current_state["current_state"] = AgentState.RESPONDING
        elif action == "error":
            self.current_state["error"] = payload.get("message", "Unknown error")
            self.current_state["current_state"] = AgentState.ERROR
        elif action == "reset":
            self.current_state = create_initial_state()

        return self.current_state

    def get_state(self) -> AgentGraphState:
        """Get current agent state"""
        return self.current_state

    def reset(self) -> None:
        """Reset agent state"""
        self.current_state = create_initial_state()
