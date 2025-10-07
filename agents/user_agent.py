from typing import Dict, Any, List
from agents.base_agent import BaseAgent
from loguru import logger


class UserAgent(BaseAgent):
    """Agent specialized in managing user information and workspace details."""
    
    def __init__(self):
        super().__init__(
            role="User Information Manager",
            goal="Retrieve and manage user information, workspace details, and authentication data",
            backstory="You are an expert at managing user data and workspace information, ensuring proper access and permissions."
        )
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Execute user-related tasks."""
        try:
            # Determine action
            action = await self._determine_action(task)
            
            if "get_users" in action.lower() or "list users" in action.lower():
                return await self._get_all_users()
            elif "get_user" in action.lower():
                return await self._get_specific_user(context)
            elif "get_self" in action.lower() or "workspace info" in action.lower():
                return await self._get_self_info()
            elif "find user" in action.lower():
                return await self._find_user(task, context)
            else:
                return self.format_response(
                    success=False,
                    data=None,
                    message="Could not determine user action"
                )
                
        except Exception as e:
            logger.error(f"User Agent error: {e}")
            return self.format_response(
                success=False,
                data=None,
                message=f"User operation failed: {str(e)}"
            )
    
    async def _determine_action(self, task: str) -> str:
        """Determine what user action to take."""
        prompt = f"""What user-related action is needed?
Task: {task}

Actions: get_users, get_user, get_self, find_user

Return only the action name."""
        
        response = await self.llm.ainvoke(prompt)
        return response.content.strip()
    
    async def _get_all_users(self) -> Dict[str, Any]:
        """Get all users in the workspace."""
        users = await self.mcp_client.get_users()
        
        return self.format_response(
            success=True,
            data=users,
            message=f"Retrieved {len(users)} users from workspace"
        )
    
    async def _get_specific_user(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get a specific user by ID."""
        user_id = context.get("user_id")
        
        if not user_id:
            return self.format_response(
                success=False,
                data=None,
                message="No user_id provided"
            )
        
        user = await self.mcp_client.get_user(user_id)
        
        return self.format_response(
            success=True,
            data=user,
            message=f"Retrieved user information for {user_id}"
        )
    
    async def _get_self_info(self) -> Dict[str, Any]:
        """Get bot user and workspace information."""
        info = await self.mcp_client.get_self()
        
        return self.format_response(
            success=True,
            data=info,
            message="Retrieved workspace and bot information"
        )
    
    async def _find_user(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Find a user by name or email."""
        # Extract search criteria
        search_prompt = f"""Extract the user search criteria from this task:
Task: {task}

What are we searching for? (name, email, or other identifier)
Return just the search term."""
        
        response = await self.llm.ainvoke(search_prompt)
        search_term = response.content.strip().lower()
        
        # Get all users
        all_users = await self.mcp_client.get_users()
        
        # Filter users
        matching_users = []
        for user in all_users:
            user_name = user.get("name", "").lower()
            user_email = user.get("email", "").lower()
            
            if search_term in user_name or search_term in user_email:
                matching_users.append(user)
        
        return self.format_response(
            success=len(matching_users) > 0,
            data=matching_users,
            message=f"Found {len(matching_users)} matching users"
        )
    
    async def get_user_permissions(self, user_id: str) -> Dict[str, Any]:
        """Get user permissions and access level (if available)."""
        try:
            user = await self.mcp_client.get_user(user_id)
            
            # Analyze user role and permissions
            analysis_prompt = f"""Analyze this user data and describe their access level:
{user}

Describe their role and permissions in the workspace."""
            
            response = await self.llm.ainvoke(analysis_prompt)
            
            return self.format_response(
                success=True,
                data={"user": user, "analysis": response.content},
                message="Retrieved user permissions"
            )
        except Exception as e:
            return self.format_response(
                success=False,
                data=None,
                message=f"Failed to get permissions: {str(e)}"
            )