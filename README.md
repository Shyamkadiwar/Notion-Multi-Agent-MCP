# Notion MCP AI Agents

> **Intelligent Multi-Agent System for Notion Workspace Management**

A sophisticated AI-powered system that uses multiple specialized agents to automate and enhance Notion workspace operations through natural language interactions. Built with LangGraph orchestration and powered by Groq's LLM capabilities.

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2.45-green.svg)](https://github.com/langchain-ai/langgraph)
[![Notion API](https://img.shields.io/badge/Notion%20API-2022--06--28-orange.svg)](https://developers.notion.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## What This Project Does

**Notion MCP AI Agents** transforms how you interact with your Notion workspace by providing an intelligent, multi-agent system that can:

- **Intelligent Search**: Find pages, databases, and content across your workspace using natural language queries
- **Content Management**: Create, update, and organize pages and databases automatically
- **Workspace Organization**: Move, duplicate, and restructure your Notion content efficiently  
- **Comment Management**: Handle comments and discussions on pages
- **User Management**: Retrieve user information and workspace details
- **Natural Language Interface**: Interact with your Notion workspace using plain English commands

### Key Capabilities

- **Multi-Step Task Execution**: Break down complex requests into coordinated agent actions
- **Context-Aware Operations**: Agents share information and build upon each other's work
- **Error Recovery**: Robust error handling with retry mechanisms and fallback strategies
- **Loop Prevention**: Intelligent routing prevents infinite loops and ensures task completion
- **Extensible Architecture**: Easy to add new agents and capabilities

## Architecture Overview

The system uses a **hub-and-spoke architecture** with intelligent orchestration:

![Graph](./assets/graph.png)

### Agent Specializations

| Agent | Role | Capabilities |
|-------|------|-------------|
| **Search Agent** | Information Retrieval | Search workspace, filter results, analyze content |
| **Content Agent** | Content Management | Create/update pages & databases, rich text formatting |
| **Management Agent** | Workspace Organization | Move pages, duplicate content, batch operations |
| **Comment Agent** | Discussion Management | Create comments, retrieve discussions |
| **User Agent** | User Information | Get user details, workspace members |

## Technology Stack

### Core Framework
- **[LangGraph](https://github.com/langchain-ai/langgraph)** `0.2.45` - Multi-agent workflow orchestration
- **[LangChain](https://github.com/langchain-ai/langchain)** `0.3.7` - LLM integration and chaining
- **[LangChain-Groq](https://github.com/langchain-ai/langchain)** `0.2.1` - Groq LLM integration

### AI & Language Models
- **[Groq](https://groq.com/)** - Ultra-fast LLM inference (Llama 3.3 70B)
- **Natural Language Processing** - Task understanding and content generation

### APIs & Protocols
- **[Notion API](https://developers.notion.com/)** `v2022-06-28` - Workspace integration
- **[MCP Protocol](https://github.com/modelcontextprotocol/python-sdk)** `1.1.2` - Model Context Protocol
- **[Notion Client](https://github.com/ramnes/notion-sdk-py)** `2.2.1` - Python SDK for Notion

### Data & Validation
- **[Pydantic](https://pydantic-docs.helpmanual.io/)** `2.10.3` - Data validation and settings
- **[Pydantic Settings](https://pydantic-docs.helpmanual.io/)** `2.6.1` - Configuration management


## 🔄 Workflow Examples

### Content Creation Flow
```
User: "Create a new project page for mobile app development"
  ↓
Supervisor: Analyzes task → Routes to Search Agent
  ↓
Search Agent: Finds suitable parent page
  ↓
Supervisor: Routes to Content Agent
  ↓
Content Agent: Creates structured page with content
  ↓
Finalize: Returns success with page details
```

### Content Update Flow
```
User: "Update my JavaScript learning page with new resources"
  ↓
Supervisor: Routes to Search Agent
  ↓
Search Agent: Finds "JavaScript learning" page
  ↓
Supervisor: Routes to Content Agent
  ↓
Content Agent: Adds new content blocks
  ↓
Finalize: Returns updated page information
```