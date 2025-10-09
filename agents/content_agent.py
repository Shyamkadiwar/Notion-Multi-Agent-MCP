# agents/content_agent.py
from typing import Dict, Any, Optional, List
from agents.base_agent import BaseAgent
from loguru import logger
import json
import re

class ContentAgent(BaseAgent):
    """Agent specialized in creating and updating Notion pages and databases."""
    
    def __init__(self):
        super().__init__(
            role="Content Creator & Editor",
            goal="Create, update, and manage Notion pages and databases with well-structured content",
            backstory="You are an expert content manager who understands document structure, database design, and effective information organization. You create clear, well-formatted content."
        )
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        try:
            action_plan = await self._plan_action(task, context)
            
            if "create_page" in action_plan.lower():
                parent_id = context.get("parent_id")
                if not parent_id:
                    # Try to find a suitable parent page
                    parent_id = await self._find_suitable_parent()
                    if not parent_id:
                        return self.format_response(
                            success=False,
                            data=None,
                            message="Cannot create page. No suitable parent page found in workspace."
                        )
                    context["parent_id"] = parent_id
                return await self._create_page_from_task(task, context)
            elif "update_page" in action_plan.lower():
                return await self._update_page_from_task(task, context)
            elif "create_database" in action_plan.lower():
                parent_id = context.get("parent_id")
                if not parent_id:
                    return self.format_response(
                        success=False,
                        data=None,
                        message="Cannot create database. Parent page ID not found in context."
                    )
                return await self._create_database_from_task(task, context)
            elif "update_database" in action_plan.lower():
                return await self._update_database_from_task(task, context)
            else:
                return self.format_response(
                    success=False,
                    data=None,
                    message="Could not determine content action"
                )
                
        except Exception as e:
            logger.error(f"Content Agent error: {e}")
            return self.format_response(
                success=False,
                data=None,
                message=f"Content operation failed: {str(e)}"
            )
    
    async def _plan_action(self, task: str, context: Dict[str, Any]) -> str:
        prompt = f"""Analyze this task and determine the appropriate action:
Task: {task}
Context: {context}

Available actions:
- create_page: Create a new page
- update_page: Update existing page (use this when modifying, editing, or adding content to an existing page)
- create_database: Create a new database
- update_database: Update database structure

Guidelines:
- If the task mentions "modify", "update", "edit", "add to", or "change" an existing page, use update_page
- If the task mentions creating something new, use create_page
- If page_id is available in context, prefer update_page

Return ONLY the action name."""
        
        response = await self.llm.ainvoke(prompt)
        return response.content.strip()
    
    async def _find_suitable_parent(self) -> Optional[str]:
        """Find a suitable parent page in the workspace."""
        try:
            pages = await self.mcp_client.get_workspace_pages()
            if pages:
                # Return the first page found as a suitable parent
                return pages[0].get("id")
            return None
        except Exception as e:
            logger.warning(f"Could not find suitable parent: {e}")
            return None
    
    async def _create_page_from_task(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a page based on task description."""
        content_prompt = f"""Create content for a Notion page based on this task.
        
Task: {task}
Context: {context}

Return ONLY a valid JSON object with keys for 'title', 'properties', and 'children'.
Ensure the 'children' value is a JSON array of Notion block objects.
The 'properties' key must include a 'title' property with the correct Notion rich text format.

Example JSON:
{{
  "title": "My New Page Title",
  "properties": {{
    "title": {{
      "title": [
        {{
          "text": {{
            "content": "My New Page Title"
          }}
        }}
      ]
    }}
  }},
  "children": [
    {{
      "object": "block",
      "type": "paragraph",
      "paragraph": {{
        "rich_text": [
          {{
            "type": "text",
            "text": {{
              "content": "This is the initial content for the page."
            }}
          }}
        ]
      }}
    }}
  ]
}}
"""
        response = await self.llm.ainvoke(content_prompt)
        
        try:
            json_str = self._extract_json_from_response(response.content)
            page_data = json.loads(json_str)
            
            title = page_data.get("title", "New Page from AI")
            properties = page_data.get("properties", {})
            properties["title"] = {"title": [{"text": {"content": title}}]}
            children = page_data.get("children", [])

            result = await self.mcp_client.create_page(
                parent=context.get("parent_id"),
                properties=properties,
                children=children
            )
            
            return self.format_response(
                success=True,
                data=result,
                message=f"Created page: {title}"
            )
            
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse LLM response for page creation: {e}. Using simplified creation.")
            
            title = "New Page from Task"
            properties = {"title": {"title": [{"text": {"content": title}}]}}
            children = []

            result = await self.mcp_client.create_page(
                parent=context.get("parent_id"),
                properties=properties,
                children=children
            )
            return self.format_response(
                success=True,
                data=result,
                message="Created a basic fallback page"
            )
    
    async def _update_page_from_task(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Update a page based on task description."""
        page_id = context.get("page_id")
        if not page_id:
            return self.format_response(
                success=False,
                data=None,
                message="No page_id provided in context"
            )
        
        update_prompt = f"""Determine what to update on the page based on the task:
Task: {task}
Current page ID: {page_id}

Return ONLY a JSON object with optional keys for 'properties' and 'children'.
The 'children' value must be a JSON array of Notion block objects to be appended to the page.

For tasks about "AI Agents", create comprehensive, informative content about artificial intelligence agents.
For tasks that mention adding content "at the end" or "appending", create appropriate block content.

If the task is about AI Agents, create multiple paragraphs with rich content about:
- What AI agents are
- Their capabilities and applications
- How they work
- Benefits and use cases

Example JSON structure for AI Agents content:
{{ 
  "children": [
    {{
      "object": "block",
      "type": "heading_2",
      "heading_2": {{
        "rich_text": [
          {{
            "type": "text",
            "text": {{
              "content": "AI Agents"
            }}
          }}
        ]
      }}
    }},
    {{
      "object": "block",
      "type": "paragraph",
      "paragraph": {{
        "rich_text": [
          {{
            "type": "text",
            "text": {{
              "content": "AI agents are autonomous software programs that can perceive their environment, make decisions, and take actions to achieve specific goals. They combine artificial intelligence techniques with automated reasoning to perform complex tasks without constant human supervision."
            }}
          }}
        ]
      }}
    }},
    {{
      "object": "block",
      "type": "paragraph",
      "paragraph": {{
        "rich_text": [
          {{
            "type": "text",
            "text": {{
              "content": "These intelligent systems can process natural language, analyze data, learn from experience, and adapt their behavior based on feedback. Modern AI agents are being used in customer service, content creation, data analysis, and workflow automation across various industries."
            }}
          }}
        ]
      }}
    }}
  ]
}}
"""
        response = await self.llm.ainvoke(update_prompt)
        
        try:
            json_str = self._extract_json_from_response(response.content)
            update_data = json.loads(json_str)
            properties = update_data.get("properties", {})
            children = update_data.get("children", [])

            result = await self.mcp_client.update_page(
                page_id=page_id,
                properties=properties,
                children=children
            )
            
            return self.format_response(
                success=True,
                data=result,
                message="Updated page successfully"
            )
        except Exception as e:
            return self.format_response(
                success=False,
                data=None,
                message=f"Update failed: {str(e)}"
            )
    
    async def _create_database_from_task(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a database based on task description."""
        db_prompt = f"""Design a database for this task:
Task: {task}

Return ONLY a JSON object with keys for 'title' and 'properties'.
Example for properties: {{ "Name": {{"title": {{}}}}, "Status": {{"select": {{"options": [{{"name": "Todo"}}, {{"name": "In Progress"}}, {{"name": "Done"}}]}} }} }}
Example for title: "Project Tracker"
"""
        response = await self.llm.ainvoke(db_prompt)
        
        try:
            json_str = self._extract_json_from_response(response.content)
            db_data = json.loads(json_str)
            
            title = db_data.get("title", "New Database")
            properties = db_data.get("properties", {})
            
            result = await self.mcp_client.create_database(
                parent=context.get("parent_id", ""),
                title=title,
                properties=properties
            )
            
            return self.format_response(
                success=True,
                data=result,
                message=f"Created database: {title}"
            )
        except Exception as e:
            return self.format_response(
                success=False,
                data=None,
                message=f"Database creation failed: {str(e)}"
            )
    
    async def _update_database_from_task(self, task: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Update database structure based on task."""
        database_id = context.get("database_id")
        if not database_id:
            return self.format_response(
                success=False,
                data=None,
                message="No database_id provided"
            )
        
        update_prompt = f"""Analyze the task and context to identify updates to a database.
Task: {task}
Context: {context}

Return ONLY a JSON object with optional keys for 'title' and 'properties' to update the database.
Example: {{ "properties": {{ "Status": {{ "select": {{ "options": [{{"name": "Done"}}, {{"name": "Needs Review"}}] }} }} }} }}
"""
        response = await self.llm.ainvoke(update_prompt)
        
        try:
            json_str = self._extract_json_from_response(response.content)
            update_data = json.loads(json_str)
            
            title_update = update_data.get("title")
            properties_update = update_data.get("properties")
            
            result = await self.mcp_client.update_database(
                database_id=database_id,
                properties=properties_update,
                title=title_update
            )
            
            return self.format_response(
                success=True,
                data=result,
                message="Updated database successfully"
            )
        except Exception as e:
            return self.format_response(
                success=False,
                data=None,
                message=f"Update failed: {str(e)}"
            )
    
    def _extract_json_from_response(self, response_text: str) -> str:
        """Extract JSON from LLM response, handling various formats and edge cases."""
        try:
            # Clean up the response
            text = response_text.strip()
            
            # Remove markdown code blocks
            if text.startswith("```json"):
                text = text[len("```json"):].strip()
            elif text.startswith("```"):
                text = text[len("```"):].strip()
            
            if text.endswith("```"):
                text = text[:-len("```")].strip()
            
            # Try to find JSON object using regex
            json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            matches = re.findall(json_pattern, text, re.DOTALL)
            
            if matches:
                # Try each match until we find valid JSON
                for match in matches:
                    try:
                        # Test if it's valid JSON
                        json.loads(match)
                        return match
                    except json.JSONDecodeError:
                        continue
            
            # If no regex match, try to extract between first { and last }
            start_idx = text.find('{')
            end_idx = text.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and start_idx < end_idx:
                potential_json = text[start_idx:end_idx + 1]
                # Test if it's valid JSON
                json.loads(potential_json)
                return potential_json
            
            # If all else fails, return the cleaned text
            return text
            
        except Exception as e:
            logger.warning(f"Failed to extract JSON from response: {e}")
            # Return the original text as fallback
            return response_text.strip()