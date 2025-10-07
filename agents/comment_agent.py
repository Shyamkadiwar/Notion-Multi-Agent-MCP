from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from loguru import logger


class CommentAgent(BaseAgent):
    """Agent specialized in managing comments and discussions on Notion pages."""
    
    def __init__(self):
        super().__init__(
            role="Discussion Manager",
            goal="Create meaningful comments, track discussions, and facilitate collaboration through Notion comments",
            backstory="You are a collaboration expert who knows how to facilitate productive discussions and provide constructive feedback through comments."
        )
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute comment-related tasks."""
        try:
            # Determine action
            action = await self._determine_action(task)
            
            if "create" in action.lower() or "add" in action.lower():
                return await self._create_comment(task, context)
            elif "get" in action.lower() or "retrieve" in action.lower():
                return await self._get_comments(task, context)
            elif "summarize" in action.lower():
                return await self._summarize_comments(task, context)
            else:
                return self.format_response(
                    success=False,
                    data=None,
                    message="Could not determine comment action"
                )
                
        except Exception as e:
            logger.error(f"Comment Agent error: {e}")
            return self.format_response(
                success=False,
                data=None,
                message=f"Comment operation failed: {str(e)}"
            )
    
    async def _determine_action(self, task: str) -> str:
        """Determine what comment action to take."""
        prompt = f"""What comment action is needed?
Task: {task}

Actions: create, get, summarize

Return only the action name."""
        
        response = await self.llm.ainvoke(prompt)
        return response.content.strip()
    
    async def _create_comment(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a comment on a page."""
        page_id = context.get("page_id")
        
        if not page_id:
            return self.format_response(
                success=False,
                data=None,
                message="No page_id provided"
            )
        
        # Generate comment content
        comment_prompt = f"""Generate a helpful, constructive comment for this situation:
Task: {task}
Context: {context}

Write a clear, professional comment that adds value to the discussion.
Keep it concise and actionable."""
        
        response = await self.llm.ainvoke(comment_prompt)
        comment_content = response.content.strip()
        
        # Create comment via MCP
        result = await self.mcp_client.create_comment(page_id, comment_content)
        
        return self.format_response(
            success=True,
            data=result,
            message=f"Added comment to page {page_id}"
        )
    
    async def _get_comments(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve comments from a page."""
        page_id = context.get("page_id")
        
        if not page_id:
            return self.format_response(
                success=False,
                data=None,
                message="No page_id provided"
            )
        
        # Get comments
        comments = await self.mcp_client.get_comments(page_id)
        
        return self.format_response(
            success=True,
            data=comments,
            message=f"Retrieved {len(comments)} comments"
        )
    
    async def _summarize_comments(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get comments and create a summary."""
        page_id = context.get("page_id")
        
        if not page_id:
            return self.format_response(
                success=False,
                data=None,
                message="No page_id provided"
            )
        
        # Get comments
        comments = await self.mcp_client.get_comments(page_id)
        
        if not comments:
            return self.format_response(
                success=True,
                data={"summary": "No comments found"},
                message="No comments to summarize"
            )
        
        # Summarize using LLM
        summary_prompt = f"""Summarize these comments into key points and action items:

Comments:
{comments}

Provide:
1. Key discussion points
2. Action items mentioned
3. Unresolved questions
4. Overall sentiment"""
        
        response = await self.llm.ainvoke(summary_prompt)
        summary = response.content
        
        return self.format_response(
            success=True,
            data={"summary": summary, "comment_count": len(comments)},
            message="Generated comment summary"
        )
    
    async def batch_comment(self, page_ids: List[str], comment_template: str) -> Dict[str, Any]:
        """Add the same comment to multiple pages."""
        results = []
        
        for page_id in page_ids:
            try:
                result = await self.mcp_client.create_comment(page_id, comment_template)
                results.append({"page_id": page_id, "success": True})
            except Exception as e:
                logger.error(f"Failed to comment on {page_id}: {e}")
                results.append({"page_id": page_id, "success": False, "error": str(e)})
        
        successful = len([r for r in results if r["success"]])
        
        return self.format_response(
            success=successful > 0,
            data=results,
            message=f"Added comments to {successful}/{len(page_ids)} pages"
        )