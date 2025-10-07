from typing import Dict, Any
from agents.base_agent import BaseAgent
from loguru import logger


class ManagementAgent(BaseAgent):
    """Agent specialized in organizing and managing Notion workspace structure."""
    
    def __init__(self):
        super().__init__(
            role="Workspace Organizer",
            goal="Organize, move, and duplicate pages to maintain a well-structured Notion workspace",
            backstory="You are a master of organization who understands information architecture and workspace efficiency. You help keep everything in its right place."
        )
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute management tasks."""
        try:
            # Determine action type
            action = await self._determine_action(task)
            
            if "move" in action.lower():
                return await self._move_pages(task, context)
            elif "duplicate" in action.lower():
                return await self._duplicate_page(task, context)
            else:
                return self.format_response(
                    success=False,
                    data=None,
                    message="Could not determine management action"
                )
                
        except Exception as e:
            logger.error(f"Management Agent error: {e}")
            return self.format_response(
                success=False,
                data=None,
                message=f"Management operation failed: {str(e)}"
            )
    
    async def _determine_action(self, task: str) -> str:
        """Determine what management action to take."""
        prompt = f"""What type of workspace management action is needed?
Task: {task}

Actions: move, duplicate, organize

Return only the action name."""
        
        response = await self.llm.ainvoke(prompt)
        return response.content.strip()
    
    async def _move_pages(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Move pages to a new location."""
        page_id = context.get("page_id")
        new_parent = context.get("new_parent_id")
        
        if not page_id or not new_parent:
            # Try to extract from task using LLM
            extraction_prompt = f"""Extract page ID and new parent ID from task:
Task: {task}
Context: {context}

Return JSON: {{"page_id": "...", "new_parent_id": "..."}}"""
            
            response = await self.llm.ainvoke(extraction_prompt)
            # Parse response (simplified for example)
            # In production, properly parse JSON response
            
        if not page_id or not new_parent:
            return self.format_response(
                success=False,
                data=None,
                message="Missing page_id or new_parent_id"
            )
        
        # Move the page
        result = await self.mcp_client.move_page(page_id, new_parent)
        
        return self.format_response(
            success=True,
            data=result,
            message=f"Moved page {page_id} to new location"
        )
    
    async def _duplicate_page(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Duplicate a page."""
        page_id = context.get("page_id")
        
        if not page_id:
            return self.format_response(
                success=False,
                data=None,
                message="No page_id provided"
            )
        
        # Duplicate the page
        result = await self.mcp_client.duplicate_page(page_id)
        
        return self.format_response(
            success=True,
            data=result,
            message=f"Duplicated page {page_id} (async operation)"
        )
    
    async def batch_move(self, page_ids: list, new_parent: str) -> Dict[str, Any]:
        """Move multiple pages at once."""
        results = []
        
        for page_id in page_ids:
            try:
                result = await self.mcp_client.move_page(page_id, new_parent)
                results.append({"page_id": page_id, "success": True, "data": result})
            except Exception as e:
                logger.error(f"Failed to move {page_id}: {e}")
                results.append({"page_id": page_id, "success": False, "error": str(e)})
        
        successful = len([r for r in results if r["success"]])
        
        return self.format_response(
            success=successful > 0,
            data=results,
            message=f"Moved {successful}/{len(page_ids)} pages successfully"
        )