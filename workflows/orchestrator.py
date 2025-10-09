# workflows/orchestrator.py
from typing import Dict, Any, List, Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq
from agents.search_agent import SearchAgent
from agents.content_agent import ContentAgent
from agents.management_agent import ManagementAgent
from agents.comment_agent import CommentAgent
from agents.user_agent import UserAgent
from config.settings import settings
from loguru import logger
from config.settings import Settings
import os

class AgentState(TypedDict):
    """State passed between agents in the workflow."""
    task: str
    context: Dict[str, Any]
    results: List[Dict[str, Any]]
    current_agent: str
    next_action: str
    final_output: Dict[str, Any]


class NotionOrchestrator:
    """Orchestrates multiple agents using LangGraph to handle complex Notion tasks."""
    
    def __init__(self):
        # Validate required settings
        if not settings.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY is required. Please set it in your .env file or environment variables."
            )
        
        self.search_agent = SearchAgent()
        self.content_agent = ContentAgent()
        self.management_agent = ManagementAgent()
        self.comment_agent = CommentAgent()
        self.user_agent = UserAgent()
        
        self.supervisor = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model or "llama-3.1-8b-instant",
            temperature=0.3
        )
        
        self.workflow = self._build_workflow()
        
        logger.info("Notion Orchestrator initialized with all agents")
    
    def _build_workflow(self) -> StateGraph:
        workflow = StateGraph(AgentState)
        
        workflow.add_node("supervisor", self._supervisor_node)
        workflow.add_node("search", self._search_node)
        workflow.add_node("content", self._content_node)
        workflow.add_node("management", self._management_node)
        workflow.add_node("comment", self._comment_node)
        workflow.add_node("user", self._user_node)
        workflow.add_node("finalize", self._finalize_node)
        
        workflow.set_entry_point("supervisor")
        
        workflow.add_conditional_edges(
            "supervisor",
            self._route_to_agent,
            {
                "search": "search",
                "content": "content",
                "management": "management",
                "comment": "comment",
                "user": "user",
                "finalize": "finalize",
                "end": END
            }
        )
        
        # All agents return to supervisor for next decision
        for agent in ["search", "content", "management", "comment", "user"]:
            workflow.add_edge(agent, "supervisor")
        
        workflow.add_edge("finalize", END)
        
        return workflow.compile()
    
    async def _supervisor_node(self, state: AgentState) -> AgentState:
        """Supervisor decides which agent to call next, with improved logic."""
        task = state["task"]
        results = state.get("results", [])
        context = state.get("context", {})
        
        # Debug logging
        logger.info(f"Supervisor analyzing task: {task}")
        logger.info(f"Current context keys: {list(context.keys())}")
        logger.info(f"Results so far: {[r['agent'] for r in results]}")
        
        # Check for repeated failures to avoid loops
        last_actions = [r["agent"] for r in results[-5:]]
        if len(last_actions) > 3 and all(action in ["search", "content"] for action in last_actions):
            # If the supervisor is stuck in a search/content loop, force it to finalize
            logger.warning("Supervisor is in a search/content loop. Forcing to finalize.")
            state["next_action"] = "finalize"
            state["current_agent"] = "supervisor"
            return state
        
        # If we have successfully completed a content operation and have content_result, finalize
        if context.get("content_result") and len([r for r in results if r["agent"] == "content"]) >= 1:
            if ("update" in task.lower() or "add" in task.lower() or "modify" in task.lower()):
                logger.info("Content operation completed successfully. Finalizing task.")
                state["next_action"] = "finalize"
                state["current_agent"] = "supervisor"
                return state
        
        # Explicit logic for page modification tasks
        if ("modify" in task.lower() or "update" in task.lower() or "add" in task.lower()) and "page" in task.lower():
            if not context.get("page_id") and "search" not in [r["agent"] for r in results]:
                logger.info("Task requires page modification but no page_id found. Forcing search first.")
                state["next_action"] = "search"
                state["current_agent"] = "supervisor"
                return state
            elif context.get("page_id") and "content" not in [r["agent"] for r in results]:
                logger.info("Page ID found and task requires content modification. Using content agent.")
                state["next_action"] = "content"
                state["current_agent"] = "supervisor"
                return state

        # Analyze what's been done and what's next
        prompt = f"""You are a supervisor coordinating AI agents to complete Notion tasks.

Task: {task}
Context available: {list(context.keys())}
Completed actions: {[r["agent"] for r in results]}

Available agents:
- search: Search Notion workspace and connected tools.
- content: Create/update pages and databases.
- management: Move/duplicate pages.
- comment: Add/retrieve comments.
- user: Get user information.
- finalize: Compile final results.
- end: Task is complete.

Decision rules:
1. If task contains "update", "modify", "add content" AND page_id is available in context: use **content**
2. If task contains "update", "modify", "add content" AND no page_id in context: use **search**
3. If task is about creating new pages/databases AND parent_id is available: use **content**
4. If task is about creating new pages/databases AND no parent_id: use **search**
5. If task is about finding information only: use **search**
6. If task is about user/workspace info: use **user**
7. If task seems completed: use **finalize**

Current situation:
- Task involves: {task}
- Available context keys: {list(context.keys())}
- Actions completed: {[r["agent"] for r in results]}

Based on the above rules, what should be the next action?
Return ONLY ONE WORD: search, content, management, comment, user, finalize, or end"""
        
        response = await self.supervisor.ainvoke(prompt)
        response_text = response.content.strip().lower()
        
        # Extract the action from the response (look for valid actions in the text)
        valid_actions = ["search", "content", "management", "comment", "user", "finalize", "end"]
        next_action = "finalize"  # default fallback
        
        # First try to find exact word matches to avoid partial matching issues
        import re
        for action in valid_actions:
            # Look for the action as a standalone word (not part of another word)
            pattern = r'\b' + re.escape(action) + r'\b'
            if re.search(pattern, response_text, re.IGNORECASE):
                next_action = action
                break
        
        # If no exact match found, fall back to substring matching
        if next_action == "finalize":
            for action in valid_actions:
                if action in response_text:
                    next_action = action
                    break
        
        logger.info(f"Supervisor raw response: {response_text}")
        logger.info(f"Extracted action: {next_action}")
        
        logger.info(f"Supervisor decision: {next_action}")
        
        state["next_action"] = next_action
        state["current_agent"] = "supervisor"
        
        return state
    
    def _route_to_agent(self, state: AgentState) -> str:
        return state.get("next_action", "end")
    
    async def _search_node(self, state: AgentState) -> AgentState:
        result = await self.search_agent.execute(state["task"], state.get("context", {}))
        
        state["results"].append({
            "agent": "search",
            "result": result
        })
        
        # Update context with search results
        if result["success"] and result["data"]:
            state["context"] = result["data"]
            # Extract a single page ID if possible to pass to a content agent
            if result["data"].get("search_results"):
                first_result = result["data"]["search_results"][0]
                if first_result["object"] == "page":
                    # For page updates, we need page_id, for creating child pages we need parent_id
                    state["context"]["page_id"] = first_result["id"]
                    state["context"]["parent_id"] = first_result["id"]
                    logger.info(f"Found page ID: {first_result['id']} from search.")
                elif first_result["object"] == "database":
                    state["context"]["database_id"] = first_result["id"]
                    state["context"]["parent_id"] = first_result["id"]
                    logger.info(f"Found database ID: {first_result['id']} from search.")
        
        state["current_agent"] = "search"
        return state
    
    async def _content_node(self, state: AgentState) -> AgentState:
        result = await self.content_agent.execute(state["task"], state.get("context", {}))
        
        state["results"].append({
            "agent": "content",
            "result": result
        })
        
        if result["success"] and result["data"]:
            state["context"]["content_result"] = result["data"]
        
        state["current_agent"] = "content"
        return state
    
    # ... (other agent nodes remain unchanged) ...
    async def _management_node(self, state: AgentState) -> AgentState:
        # Placeholder for future logic
        result = await self.management_agent.execute(state["task"], state.get("context", {}))
        state["results"].append({"agent": "management", "result": result})
        state["current_agent"] = "management"
        return state

    async def _comment_node(self, state: AgentState) -> AgentState:
        # Placeholder for future logic
        result = await self.comment_agent.execute(state["task"], state.get("context", {}))
        state["results"].append({"agent": "comment", "result": result})
        state["current_agent"] = "comment"
        return state

    async def _user_node(self, state: AgentState) -> AgentState:
        # Placeholder for future logic
        result = await self.user_agent.execute(state["task"], state.get("context", {}))
        state["results"].append({"agent": "user", "result": result})
        if result["success"] and result["data"]:
            state["context"]["user_data"] = result["data"]
        state["current_agent"] = "user"
        return state
    
    async def _finalize_node(self, state: AgentState) -> AgentState:
        results = state.get("results", [])
        
        summary_prompt = f"""Summarize the completion of this task:

Original Task: {state['task']}

Agent Actions:
{results}

Provide:
1. What was accomplished
2. Key outcomes
3. Any relevant links or IDs
4. Success status"""
        
        response = await self.supervisor.ainvoke(summary_prompt)
        
        success_status = all(r["result"]["success"] for r in results)
        state["final_output"] = {
            "task": state["task"],
            "summary": response.content,
            "all_results": results,
            "success": success_status
        }
        
        logger.info("Task finalized")
        return state
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        logger.info(f"Starting task: {task}")
        
        initial_state = AgentState(
            task=task,
            context=context or {},
            results=[],
            current_agent="",
            next_action="",
            final_output={}
        )
        
        try:
            final_state = await self.workflow.ainvoke(initial_state, config={"recursion_limit": 50})
            return final_state["final_output"]
            
        except Exception as e:
            logger.error(f"Workflow execution failed: {e}")
            return {
                "task": task,
                "success": False,
                "error": str(e),
                "results": initial_state.get("results", [])
            }