# mcp/mcp_client.py
import httpx
import asyncio
from typing import Dict, Any, List, Optional
from config.settings import settings
from loguru import logger

class NotionMCPClient:
    def __init__(self):
        self.base_url = "https://api.notion.com/v1"
        self.token = settings.notion_mcp_token
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Notion-Version": "2022-06-28"
        }
        self.timeout = settings.timeout
        self.max_retries = settings.max_retries
        logger.info("Initialized Notion MCP Client (using Notion API)")

    async def _make_request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        """Helper to make an HTTP request with exponential backoff."""
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.request(
                        method,
                        url,
                        headers=self.headers,
                        timeout=self.timeout,
                        **kwargs
                    )
                    response.raise_for_status()
                    return response
            except (httpx.RequestError, httpx.HTTPStatusError) as e:
                if isinstance(e, httpx.HTTPStatusError):
                    status_code = e.response.status_code
                    if status_code in (429, 503):
                        wait_time = 2 ** attempt
                        logger.warning(f"Request failed with status {status_code}. Retrying in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                        continue
                    elif status_code == 400:
                        logger.error(f"Bad request (400): {e.response.text}")
                        raise ValueError(f"Bad request to Notion API: {e.response.text}")
                    elif status_code == 401:
                        logger.error("Unauthorized (401): Check your Notion API token")
                        raise ValueError("Unauthorized: Check your Notion API token")
                    elif status_code == 404:
                        logger.error(f"Not found (404): {e.response.text}")
                        raise ValueError(f"Resource not found: {e.response.text}")
                    else:
                        logger.error(f"HTTP error {status_code}: {e.response.text}")
                        raise
                else:
                    logger.error(f"Request error: {e}")
                    if attempt < self.max_retries - 1:
                        wait_time = 2 ** attempt
                        logger.warning(f"Retrying in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                        continue
                    raise
        
        raise Exception(f"Failed to make request after {self.max_retries} attempts.")

    async def call_tool(self, tool_name: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
        endpoint_map = {
            "search": self._search,
            "fetch": self._fetch,
            "create-pages": self._create_page,
            "update-page": self._update_page,
            "move-pages": self._move_page,
            "duplicate-page": self._duplicate_page,
            "create-database": self._create_database,
            "update-database": self._update_database,
            "create-comment": self._create_comment,
            "get-comments": self._get_comments,
            "get-users": self._get_users,
            "get-user": self._get_user,
            "get-self": self._get_self
        }
        handler = endpoint_map.get(tool_name)
        if not handler:
            raise ValueError(f"Unknown tool: {tool_name}")
        return await handler(parameters)
    
    async def _search(self, params: Dict) -> List[Dict]:
        try:
            payload = {}
            
            # Add query if provided
            query = params.get("query", "")
            if query:
                payload["query"] = query
            
            # Add filter if provided - fix the filter format according to Notion API
            filter_param = params.get("filter")
            if filter_param:
                # Handle different filter types according to Notion API spec
                if isinstance(filter_param, dict):
                    if "property" in filter_param and filter_param["property"] == "object":
                        # Object type filter
                        payload["filter"] = {
                            "value": filter_param["value"],
                            "property": "object"
                        }
                    else:
                        payload["filter"] = filter_param
            
            # If no query and no filter, search for all pages
            if not payload:
                payload = {
                    "filter": {
                        "value": "page",
                        "property": "object"
                    }
                }

            response = await self._make_request(
                "POST",
                f"{self.base_url}/search",
                json=payload
            )
            result = response.json()
            logger.info(f"Search found {len(result.get('results', []))} results")
            return result.get("results", [])
        except httpx.HTTPError as e:
            logger.error(f"Search error: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response body: {e.response.text}")
            raise
        except Exception as e:
            logger.error(f"Unexpected search error: {e}")
            logger.error(f"Search payload was: {payload}")
            raise

    async def _fetch(self, params: Dict) -> Dict[str, Any]:
        page_url = params.get("url", "")
        page_id = page_url.split("-")[-1].split("?")[0] if page_url else params.get("page_id", "")
        if not page_id:
            raise ValueError("Page ID is required for fetch operation.")
        try:
            response = await self._make_request("GET", f"{self.base_url}/pages/{page_id}")
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Fetch error: {e}")
            raise

    async def _create_page(self, params: Dict) -> Dict[str, Any]:
        parent = params.get("parent")
        properties = params.get("properties")
        
        if not parent or not properties:
            raise ValueError("Parent and properties are required to create a page.")
        
        # Ensure proper parent format
        if isinstance(parent, str):
            # If parent is just a string ID, format it properly
            parent = {"type": "page_id", "page_id": parent}
        elif isinstance(parent, dict) and "page_id" in parent and "type" not in parent:
            parent["type"] = "page_id"
        
        payload = {
            "parent": parent,
            "properties": properties
        }
        
        # Add children if provided
        if params.get("children"):
            payload["children"] = params["children"]
        
        try:
            response = await self._make_request(
                "POST",
                f"{self.base_url}/pages",
                json=payload
            )
            result = response.json()
            logger.info(f"Created page: {result.get('id')}")
            return result
        except httpx.HTTPError as e:
            logger.error(f"Create page error: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response body: {e.response.text}")
            raise

    async def _update_page(self, params: Dict) -> Dict[str, Any]:
        page_id = params.get("page_id")
        if not page_id:
            raise ValueError("Page ID is required to update a page.")

        # Handle properties update
        if params.get("properties"):
            payload = {"properties": params["properties"]}
            try:
                response = await self._make_request(
                    "PATCH",
                    f"{self.base_url}/pages/{page_id}",
                    json=payload
                )
                page_result = response.json()
            except httpx.HTTPError as e:
                logger.error(f"Update page properties error: {e}")
                raise
        else:
            page_result = {"id": page_id}

        # Handle children (blocks) separately using append block children endpoint
        if params.get("children"):
            try:
                children_payload = {"children": params["children"]}
                response = await self._make_request(
                    "PATCH",
                    f"{self.base_url}/blocks/{page_id}/children",
                    json=children_payload
                )
                blocks_result = response.json()
                page_result["children_added"] = blocks_result
            except httpx.HTTPError as e:
                logger.error(f"Append blocks error: {e}")
                raise

        return page_result
    
    async def _move_page(self, params: Dict) -> Dict[str, Any]:
        page_id = params.get("page_id")
        new_parent = params.get("new_parent")
        if not page_id or not new_parent:
            raise ValueError("Page ID and new parent are required to move a page.")

        payload = {"parent": new_parent}
        try:
            response = await self._make_request(
                "PATCH",
                f"{self.base_url}/pages/{page_id}",
                json=payload
            )
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Move page error: {e}")
            raise

    async def _duplicate_page(self, params: Dict) -> Dict[str, Any]:
        page_id = params.get("page_id")
        if not page_id:
            raise ValueError("Page ID is required to duplicate a page.")
            
        page_data = await self._fetch({"page_id": page_id})
        new_page_params = {
            "parent": page_data.get("parent"),
            "properties": page_data.get("properties")
        }
        return await self._create_page(new_page_params)

    async def _create_database(self, params: Dict) -> Dict[str, Any]:
        if not params.get("parent") or not params.get("properties"):
            raise ValueError("Parent and properties are required to create a database.")
        
        payload = {
            "parent": params["parent"],
            "title": params.get("title", [{"text": {"content": "New Database"}}]),
            "properties": params["properties"]
        }
        try:
            response = await self._make_request(
                "POST",
                f"{self.base_url}/databases",
                json=payload
            )
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Create database error: {e}")
            raise

    async def _update_database(self, params: Dict) -> Dict[str, Any]:
        database_id = params.get("database_id")
        if not database_id:
            raise ValueError("Database ID is required to update a database.")

        payload = {}
        if params.get("title"):
            payload["title"] = params["title"]
        if params.get("properties"):
            payload["properties"] = params["properties"]
        try:
            response = await self._make_request(
                "PATCH",
                f"{self.base_url}/databases/{database_id}",
                json=payload
            )
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Update database error: {e}")
            raise

    async def _create_comment(self, params: Dict) -> Dict[str, Any]:
        if not params.get("page_id") or not params.get("content"):
            raise ValueError("Page ID and content are required to create a comment.")
        
        payload = {
            "parent": {"page_id": params["page_id"]},
            "rich_text": [{"text": {"content": params["content"]}}]
        }
        try:
            response = await self._make_request(
                "POST",
                f"{self.base_url}/comments",
                json=payload
            )
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Create comment error: {e}")
            raise

    async def _get_comments(self, params: Dict) -> List[Dict]:
        page_id = params.get("page_id")
        if not page_id:
            raise ValueError("Page ID is required to get comments.")
            
        try:
            response = await self._make_request(
                "GET",
                f"{self.base_url}/comments",
                params={"block_id": page_id}
            )
            result = response.json()
            return result.get("results", [])
        except httpx.HTTPError as e:
            logger.error(f"Get comments error: {e}")
            raise

    async def _get_users(self, params: Dict) -> List[Dict]:
        try:
            response = await self._make_request("GET", f"{self.base_url}/users")
            result = response.json()
            return result.get("results", [])
        except httpx.HTTPError as e:
            logger.error(f"Get users error: {e}")
            raise

    async def _get_user(self, params: Dict) -> Dict[str, Any]:
        user_id = params.get("user_id")
        if not user_id:
            raise ValueError("User ID is required to get a user.")
            
        try:
            response = await self._make_request("GET", f"{self.base_url}/users/{user_id}")
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Get user error: {e}")
            raise

    async def _get_self(self, params: Dict) -> Dict[str, Any]:
        try:
            response = await self._make_request("GET", f"{self.base_url}/users/me")
            return response.json()
        except httpx.HTTPError as e:
            logger.error(f"Get self error: {e}")
            raise
    
    async def search(self, query: str, filter: Optional[Dict] = None) -> List[Dict]:
        return await self.call_tool("search", {"query": query, "filter": filter})
    
    async def fetch(self, page_url: str) -> Dict[str, Any]:
        return await self.call_tool("fetch", {"url": page_url})
    
    async def create_page(self, parent: str, properties: Dict[str, Any], children: Optional[List[Dict]] = None) -> Dict[str, Any]:
        if not parent:
            raise ValueError("Parent ID is required to create a page")
            
        params = {
            "parent": {"type": "page_id", "page_id": parent},
            "properties": properties
        }
        
        if children:
            params["children"] = children
            
        return await self.call_tool("create-pages", params)
    
    async def update_page(self, page_id: str, properties: Optional[Dict[str, Any]] = None, children: Optional[List[Dict]] = None) -> Dict[str, Any]:
        params = {"page_id": page_id}
        if properties:
            params["properties"] = properties
        if children:
            params["children"] = children
        return await self.call_tool("update-page", params)
    
    async def move_page(self, page_id: str, new_parent: str) -> Dict[str, Any]:
        return await self.call_tool("move-pages", {"page_id": page_id, "new_parent": {"type": "page_id", "page_id": new_parent}})

    async def duplicate_page(self, page_id: str) -> Dict[str, Any]:
        return await self.call_tool("duplicate-page", {"page_id": page_id})
    
    async def create_database(self, parent: str, title: str, properties: Dict[str, Any]) -> Dict[str, Any]:
        formatted_title = [{"text": {"content": title}}]
        params = {
            "parent": {"type": "page_id", "page_id": parent},
            "title": formatted_title,
            "properties": properties
        }
        return await self.call_tool("create-database", params)
    
    async def update_database(self, database_id: str, properties: Optional[Dict[str, Any]] = None, title: Optional[str] = None) -> Dict[str, Any]:
        params = {"database_id": database_id}
        if properties:
            params["properties"] = properties
        if title:
            params["title"] = [{"text": {"content": title}}]
        return await self.call_tool("update-database", params)
    
    async def create_comment(self, page_id: str, content: str) -> Dict[str, Any]:
        return await self.call_tool("create-comment", {"page_id": page_id, "content": content})
    
    async def get_comments(self, page_id: str) -> List[Dict]:
        return await self.call_tool("get-comments", {"page_id": page_id})
    
    async def get_users(self) -> List[Dict]:
        return await self.call_tool("get-users", {})
    
    async def get_user(self, user_id: str) -> Dict[str, Any]:
        return await self.call_tool("get-user", {"user_id": user_id})
    
    async def get_self(self) -> Dict[str, Any]:
        return await self.call_tool("get-self", {})
    
    async def get_workspace_pages(self) -> List[Dict]:
        """Get all pages in the workspace to find suitable parents."""
        return await self.search("", {"property": "object", "value": "page"})