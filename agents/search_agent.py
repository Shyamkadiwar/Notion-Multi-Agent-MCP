# agents/search_agent.py
from typing import Dict, Any, List, Optional
from agents.base_agent import BaseAgent
from loguru import logger
import json

class SearchAgent(BaseAgent):
    """Agent specialized in searching Notion workspace and connected tools."""
    
    def __init__(self):
        super().__init__(
            role="Search Specialist",
            goal="Find relevant information across Notion workspace and integrated tools",
            backstory="You are an expert at understanding search queries and finding the most relevant information."
        )
    
    async def execute(self, task: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        try:
            search_params = await self._extract_search_params(task)
            
            results = await self.mcp_client.search(
                query=search_params.get("query", ""),
                filter=search_params.get("filter")
            )
            
            analyzed_results = await self._analyze_results(results, task)
            
            context = context or {}
            context["search_results"] = analyzed_results

            return self.format_response(
                success=True,
                data=context,
                message=f"Found {len(analyzed_results)} relevant results"
            )
            
        except Exception as e:
            logger.error(f"Search Agent error: {e}")
            logger.error(f"Task was: {task}")
            logger.error(f"Context was: {context}")
            return self.format_response(
                success=False,
                data=None,
                message=f"Search failed: {str(e)}"
            )
    
    async def _extract_search_params(self, task: str) -> Dict[str, Any]:
        """Extract the search query and optional filter from natural language task."""
        prompt = f"""You are a search query parser. Analyze the task and extract the search query and any optional filter properties.
        
Task: "{task}"
        
Return ONLY a JSON object with 'query' (string, optional) and 'filter' (JSON object, optional). If no query or filter is specified, use null.

IMPORTANT: For filter values, ONLY use "page" or "database" - never use other values like "javascript page".

Examples:
Task: "Search for meeting notes from last week"
{{ "query": "meeting notes from last week", "filter": null }}

Task: "Find all pages about project Alpha"
{{ "query": "project Alpha", "filter": {{ "property": "object", "value": "page" }} }}

Task: "get all my pages"
{{ "query": "", "filter": {{ "property": "object", "value": "page" }} }}

Task: "Find the database for projects"
{{ "query": "projects", "filter": {{ "property": "object", "value": "database" }} }}

Task: "modify my javascript page"
{{ "query": "javascript", "filter": {{ "property": "object", "value": "page" }} }}

Task: "create me a page"
{{ "query": "", "filter": {{ "property": "object", "value": "page" }} }}

Now extract the query and filter from: "{task}"
JSON:"""
        
        response = await self.llm.ainvoke(prompt)
        try:
            json_str = response.content.strip()
            if json_str.startswith("```json"):
                json_str = json_str[len("```json"):].strip()
            if json_str.endswith("```"):
                json_str = json_str[:-len("```")].strip()
                
            params = json.loads(json_str)
            
            # Validate filter values
            if params.get("filter") and params["filter"].get("value"):
                filter_value = params["filter"]["value"]
                if filter_value not in ["page", "database"]:
                    logger.warning(f"Invalid filter value '{filter_value}', defaulting to 'page'")
                    params["filter"]["value"] = "page"
            
            return params
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response for search params: {e}. Using simplified query.")
            return {"query": task, "filter": None}

    async def _analyze_results(self, results: List[Dict], original_task: str) -> List[Dict]:
        if not results:
            return []
        
        # This part of the code is not critical to the API error but needs to be robust
        # Let's keep it simple for now to avoid additional LLM calls
        return results
    
    async def search_and_fetch(self, query: str) -> Dict[str, Any]:
        search_results = await self.mcp_client.search(query)
        
        if not search_results:
            return self.format_response(
                success=False,
                data=None,
                message="No results found"
            )
        
        top_result = search_results[0]
        if "url" in top_result:
            content = await self.mcp_client.fetch(top_result["url"])
            return self.format_response(
                success=True,
                data={"search_results": search_results, "full_content": content},
                message="Retrieved content successfully"
            )
        
        return self.format_response(
            success=True,
            data={"search_results": search_results},
            message=f"Found {len(search_results)} results"
        )