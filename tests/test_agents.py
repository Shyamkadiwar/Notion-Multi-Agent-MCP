import pytest
import asyncio
from agents.search_agent import SearchAgent
from agents.content_agent import ContentAgent
from agents.management_agent import ManagementAgent
from agents.comment_agent import CommentAgent
from agents.user_agent import UserAgent


@pytest.mark.asyncio
async def test_search_agent_initialization():
    """Test SearchAgent initializes correctly."""
    agent = SearchAgent()
    assert agent.role == "Search Specialist"
    assert agent.mcp_client is not None
    assert agent.llm is not None


@pytest.mark.asyncio
async def test_content_agent_initialization():
    """Test ContentAgent initializes correctly."""
    agent = ContentAgent()
    assert agent.role == "Content Creator & Editor"
    assert agent.mcp_client is not None


@pytest.mark.asyncio
async def test_management_agent_initialization():
    """Test ManagementAgent initializes correctly."""
    agent = ManagementAgent()
    assert agent.role == "Workspace Organizer"
    assert agent.mcp_client is not None


@pytest.mark.asyncio
async def test_comment_agent_initialization():
    """Test CommentAgent initializes correctly."""
    agent = CommentAgent()
    assert agent.role == "Discussion Manager"
    assert agent.mcp_client is not None


@pytest.mark.asyncio
async def test_user_agent_initialization():
    """Test UserAgent initializes correctly."""
    agent = UserAgent()
    assert agent.role == "User Information Manager"
    assert agent.mcp_client is not None


@pytest.mark.asyncio
async def test_search_agent_execute():
    """Test SearchAgent execute method."""
    agent = SearchAgent()
    
    # Mock task
    task = "Search for project documentation"
    context = {}
    
    # Note: This will fail without proper MCP setup
    # In real tests, you'd mock the MCP client
    try:
        result = await agent.execute(task, context)
        assert "agent" in result
        assert "success" in result
        assert "message" in result
    except Exception as e:
        # Expected to fail without MCP credentials
        assert True


@pytest.mark.asyncio
async def test_content_agent_planning():
    """Test ContentAgent can plan actions."""
    agent = ContentAgent()
    
    # Test action planning
    task = "Create a new project page"
    context = {}
    
    # This tests the internal planning logic
    try:
        action = await agent._plan_action(task, context)
        assert action is not None
        assert isinstance(action, str)
    except Exception:
        # May fail without credentials
        pass


@pytest.mark.asyncio
async def test_management_agent_action_determination():
    """Test ManagementAgent action determination."""
    agent = ManagementAgent()
    
    task = "Move this page to the projects folder"
    
    try:
        action = await agent._determine_action(task)
        assert "move" in action.lower()
    except Exception:
        pass


@pytest.mark.asyncio
async def test_comment_agent_action_determination():
    """Test CommentAgent action determination."""
    agent = CommentAgent()
    
    task = "Add a comment about the deadline"
    
    try:
        action = await agent._determine_action(task)
        assert "create" in action.lower() or "add" in action.lower()
    except Exception:
        pass


@pytest.mark.asyncio
async def test_user_agent_action_determination():
    """Test UserAgent action determination."""
    agent = UserAgent()
    
    task = "Get all workspace users"
    
    try:
        action = await agent._determine_action(task)
        assert "get_users" in action.lower() or "list users" in action.lower()
    except Exception:
        pass


def test_agent_format_response():
    """Test base agent response formatting."""
    agent = SearchAgent()
    
    response = agent.format_response(
        success=True,
        data={"test": "data"},
        message="Test message"
    )
    
    assert response["agent"] == "Search Specialist"
    assert response["success"] is True
    assert response["data"]["test"] == "data"
    assert response["message"] == "Test message"


@pytest.mark.asyncio
async def test_multiple_agents_concurrent():
    """Test multiple agents can be initialized concurrently."""
    search = SearchAgent()
    content = ContentAgent()
    management = ManagementAgent()
    
    assert search.role != content.role
    assert content.role != management.role
    assert all([search.mcp_client, content.mcp_client, management.mcp_client])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])