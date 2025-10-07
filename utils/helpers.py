from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import re


def extract_page_id(url: str) -> Optional[str]:
    """Extract page ID from a Notion URL."""
    # Notion URLs typically end with page_id like: notion.so/page-name-abc123
    match = re.search(r'([a-f0-9]{32})', url)
    return match.group(1) if match else None


def format_notion_date(date_str: str) -> str:
    """Format date string for Notion API."""
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.isoformat()
    except:
        return datetime.now().isoformat()


def parse_relative_date(relative: str) -> datetime:
    """Parse relative dates like 'last week', 'yesterday', 'next month'."""
    today = datetime.now()
    
    relative = relative.lower()
    
    if 'yesterday' in relative:
        return today - timedelta(days=1)
    elif 'last week' in relative:
        return today - timedelta(weeks=1)
    elif 'last month' in relative:
        return today - timedelta(days=30)
    elif 'next week' in relative:
        return today + timedelta(weeks=1)
    elif 'next month' in relative:
        return today + timedelta(days=30)
    else:
        return today


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Split a list into chunks of specified size."""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


def sanitize_title(title: str) -> str:
    """Sanitize title for Notion page creation."""
    # Remove special characters that might cause issues
    sanitized = re.sub(r'[^\w\s-]', '', title)
    # Limit length
    return sanitized[:100].strip()


def build_notion_content(text: str, content_type: str = "paragraph") -> List[Dict[str, Any]]:
    """Build Notion content blocks from text."""
    blocks = []
    
    if content_type == "paragraph":
        for paragraph in text.split('\n\n'):
            if paragraph.strip():
                blocks.append({
                    "object": "block",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [{"type": "text", "text": {"content": paragraph.strip()}}]
                    }
                })
    
    elif content_type == "heading":
        blocks.append({
            "object": "block",
            "type": "heading_2",
            "heading_2": {
                "rich_text": [{"type": "text", "text": {"content": text}}]
            }
        })
    
    elif content_type == "bullet_list":
        for item in text.split('\n'):
            if item.strip():
                blocks.append({
                    "object": "block",
                    "type": "bulleted_list_item",
                    "bulleted_list_item": {
                        "rich_text": [{"type": "text", "text": {"content": item.strip()}}]
                    }
                })
    
    return blocks


def extract_mentions(text: str) -> List[str]:
    """Extract @mentions from text."""
    # Find all @mentions
    mentions = re.findall(r'@(\w+)', text)
    return list(set(mentions))


def format_database_properties(properties: Dict[str, Any]) -> Dict[str, Any]:
    """Format properties for Notion database creation."""
    formatted = {}
    
    for prop_name, prop_config in properties.items():
        prop_type = prop_config.get("type", "text")
        
        if prop_type == "select":
            formatted[prop_name] = {
                "type": "select",
                "select": {
                    "options": [{"name": opt} for opt in prop_config.get("options", [])]
                }
            }
        elif prop_type == "multi_select":
            formatted[prop_name] = {
                "type": "multi_select",
                "multi_select": {
                    "options": [{"name": opt} for opt in prop_config.get("options", [])]
                }
            }
        elif prop_type == "number":
            formatted[prop_name] = {"type": "number", "number": {}}
        elif prop_type == "checkbox":
            formatted[prop_name] = {"type": "checkbox", "checkbox": {}}
        elif prop_type == "date":
            formatted[prop_name] = {"type": "date", "date": {}}
        elif prop_type == "title":
            formatted[prop_name] = {"type": "title", "title": {}}
        else:
            formatted[prop_name] = {"type": "rich_text", "rich_text": {}}
    
    return formatted


def merge_contexts(context1: Dict[str, Any], context2: Dict[str, Any]) -> Dict[str, Any]:
    """Merge two context dictionaries."""
    merged = context1.copy()
    merged.update(context2)
    return merged


def validate_page_id(page_id: str) -> bool:
    """Validate if a string is a valid Notion page ID."""
    pattern = r'^[a-f0-9]{32}'
    return bool(re.match(pattern, page_id.replace('-', '')))


def parse_task_complexity(task: str) -> str:
    """Analyze task complexity."""
    keywords = {
        "simple": ["get", "list", "show", "find"],
        "medium": ["create", "update", "add", "move"],
        "complex": ["analyze", "summarize", "organize", "migrate"]
    }
    
    task_lower = task.lower()
    
    for complexity, words in keywords.items():
        if any(word in task_lower for word in words):
            return complexity
    
    return "medium"


def estimate_tokens(text: str) -> int:
    """Rough estimation of token count."""
    # Approximate: 1 token ≈ 4 characters
    return len(text) // 4


def truncate_text(text: str, max_tokens: int = 1000) -> str:
    """Truncate text to approximate token limit."""
    max_chars = max_tokens * 4
    if len(text) <= max_chars:
        return text
    
    return text[:max_chars] + "..."


def format_error_message(error: Exception, context: str = "") -> str:
    """Format error message for logging."""
    error_type = type(error).__name__
    error_msg = str(error)
    
    formatted = f"{error_type}: {error_msg}"
    if context:
        formatted = f"{context} - {formatted}"
    
    return formatted


class RetryHelper:
    """Helper for retry logic."""
    
    @staticmethod
    async def retry_async(func, max_attempts: int = 3, delay: float = 1.0):
        """Retry an async function with exponential backoff."""
        import asyncio
        
        for attempt in range(max_attempts):
            try:
                return await func()
            except Exception as e:
                if attempt == max_attempts - 1:
                    raise
                
                wait_time = delay * (2 ** attempt)
                await asyncio.sleep(wait_time)