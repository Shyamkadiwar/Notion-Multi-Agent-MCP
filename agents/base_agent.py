from typing import Dict, Any, List
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from mcp.mcp_client import NotionMCPClient
from config.settings import settings
from loguru import logger


class BaseAgent:
    """Base class for all Notion MCP agents."""
    
    def __init__(self, role: str, goal: str, backstory: str):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        
        # Initialize Groq LLM
        self.llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.7,
            max_tokens=2048
        )
        
        # Initialize MCP client
        self.mcp_client = NotionMCPClient()
        
        # System prompt
        self.system_prompt = f"""You are {self.role}.

Goal: {self.goal}

Backstory: {self.backstory}

You have access to Notion MCP tools to interact with Notion workspace.
Always think step by step and use the appropriate tools to accomplish tasks.
"""
        
        logger.info(f"Initialized {self.role}")
    
    async def think(self, task: str, context: Dict[str, Any] = None) -> str:
        """Use LLM to think about the task and plan actions."""
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=f"Task: {task}\n\nContext: {context if context else 'None'}\n\nWhat actions should you take?")
        ]
        
        response = await self.llm.ainvoke(messages)
        return response.content
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute a task. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement execute method")
    
    def format_response(self, success: bool, data: Any, message: str) -> Dict[str, Any]:
        """Format agent response consistently."""
        return {
            "agent": self.role,
            "success": success,
            "data": data,
            "message": message
        }