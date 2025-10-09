# Notion MCP Agents - System Architecture Graph

## Agent Graph Visualization

```mermaid
graph TB
    %% Entry Point
    User[User Request] --> Orchestrator[NotionOrchestrator]
    
    %% Orchestrator Core
    Orchestrator --> Supervisor[Supervisor Node]
    
    %% Agent Nodes
    Supervisor --> SearchAgent[Search Agent]
    Supervisor --> ContentAgent[Content Agent]
    Supervisor --> ManagementAgent[Management Agent]
    Supervisor --> CommentAgent[Comment Agent]
    Supervisor --> UserAgent[User Agent]
    Supervisor --> Finalize[Finalize Node]
    
    %% Return to Supervisor
    SearchAgent --> Supervisor
    ContentAgent --> Supervisor
    ManagementAgent --> Supervisor
    CommentAgent --> Supervisor
    UserAgent --> Supervisor
    
    %% End State
    Finalize --> End[🏁 END]
    Supervisor --> End
    
    %% Base Infrastructure
    BaseAgent[BaseAgent] -.-> SearchAgent
    BaseAgent -.-> ContentAgent
    BaseAgent -.-> ManagementAgent
    BaseAgent -.-> CommentAgent
    BaseAgent -.-> UserAgent
    
    %% External Dependencies
    MCPClient[NotionMCPClient] -.-> BaseAgent
    GroqLLM[Groq LLM] -.-> BaseAgent
    NotionAPI[Notion API] -.-> MCPClient
    
    %% Styling
    classDef agentNode fill:#e1f5fe,stroke:#0277bd,stroke-width:2px
    classDef orchestratorNode fill:#f3e5f5,stroke:#7b1fa2,stroke-width:3px
    classDef infrastructureNode fill:#fff3e0,stroke:#ef6c00,stroke-width:2px
    classDef externalNode fill:#e8f5e8,stroke:#388e3c,stroke-width:2px
    
    class SearchAgent,ContentAgent,ManagementAgent,CommentAgent,UserAgent agentNode
    class Orchestrator,Supervisor,Finalize orchestratorNode
    class BaseAgent infrastructureNode
    class MCPClient,GroqLLM,NotionAPI externalNode
```

## Agent Responsibilities & Capabilities

### **NotionOrchestrator**
- **Role**: Central coordinator using LangGraph workflow
- **Capabilities**:
  - Manages agent state and workflow
  - Routes tasks to appropriate agents
  - Handles recursion and loop prevention
  - Compiles final results

### **Supervisor Node**
- **Role**: Decision-making hub
- **Capabilities**:
  - Analyzes tasks and context
  - Determines next agent to execute
  - Prevents infinite loops
  - Routes based on task requirements

### **Search Agent**
- **Role**: Search Specialist
- **Capabilities**:
  - Search Notion workspace
  - Extract search parameters from natural language
  - Filter by object type (pages/databases)
  - Analyze and rank results

### **Content Agent**
- **Role**: Content Creator & Editor
- **Capabilities**:
  - Create new pages and databases
  - Update existing content
  - Generate structured content
  - Handle rich text formatting

### **Management Agent**
- **Role**: Workspace Organizer
- **Capabilities**:
  - Move pages between locations
  - Duplicate pages
  - Batch operations
  - Workspace structure management

### **Comment Agent**
- **Role**: Comment Manager
- **Capabilities**:
  - Create comments on pages
  - Retrieve existing comments
  - Manage discussion threads

### **User Agent**
- **Role**: User Information Manager
- **Capabilities**:
  - Get user information
  - Retrieve workspace users
  - Handle user-related queries

## Workflow Decision Logic

```mermaid
flowchart TD
    Start[Task Received] --> Analyze{Analyze Task Type}
    
    Analyze -->|"update/modify + page_id exists"| Content[Content Agent]
    Analyze -->|"update/modify + no page_id"| Search[Search Agent]
    Analyze -->|"create + parent_id exists"| Content
    Analyze -->|"create + no parent_id"| Search
    Analyze -->|"find information"| Search
    Analyze -->|"user/workspace info"| User[User Agent]
    Analyze -->|"move/duplicate"| Management[Management Agent]
    Analyze -->|"comments"| Comment[Comment Agent]
    
    Search --> CheckContext{Context Updated?}
    CheckContext -->|Yes| Content
    CheckContext -->|No| Finalize[Finalize]
    
    Content --> Finalize
    Management --> Finalize
    Comment --> Finalize
    User --> Finalize
    
    Finalize --> End[Task Complete]
```

## Data Flow Architecture

```mermaid
sequenceDiagram
    participant U as User
    participant O as Orchestrator
    participant S as Supervisor
    participant SA as Search Agent
    participant CA as Content Agent
    participant MCP as MCP Client
    participant N as Notion API
    
    U->>O: Submit Task
    O->>S: Initialize State
    S->>S: Analyze Task
    S->>SA: Route to Search
    SA->>MCP: Search Request
    MCP->>N: API Call
    N-->>MCP: Results
    MCP-->>SA: Processed Results
    SA-->>S: Update Context
    S->>CA: Route to Content
    CA->>MCP: Create/Update Request
    MCP->>N: API Call
    N-->>MCP: Response
    MCP-->>CA: Result
    CA-->>S: Task Complete
    S->>O: Finalize
    O-->>U: Final Response
```

## Key Features

### **State Management**
- **AgentState**: Centralized state with task, context, results, and routing info
- **Context Passing**: Agents share information through state context
- **Result Tracking**: All agent actions are logged and tracked

### **Error Handling**
- **Loop Prevention**: Detects and breaks infinite loops
- **Graceful Degradation**: Fallback mechanisms for failed operations
- **Retry Logic**: Built-in retry with exponential backoff

### **Integration Layer**
- **MCP Client**: Unified interface to Notion API
- **Groq LLM**: AI-powered decision making and content generation
- **Settings Management**: Centralized configuration

### **Monitoring & Logging**
- **Structured Logging**: Detailed operation tracking
- **Performance Metrics**: Task completion monitoring
- **Debug Information**: Comprehensive error reporting

## Usage Patterns

### 1. **Content Creation Flow**
```
User Request → Supervisor → Search Agent (find parent) → Content Agent (create) → Finalize
```

### 2. **Content Update Flow**
```
User Request → Supervisor → Search Agent (find page) → Content Agent (update) → Finalize
```

### 3. **Information Retrieval Flow**
```
User Request → Supervisor → Search Agent (find & analyze) → Finalize
```

### 4. **Workspace Management Flow**
```
User Request → Supervisor → Management Agent (move/duplicate) → Finalize
```

This architecture provides a robust, scalable, and maintainable system for managing Notion workspace operations through intelligent agent coordination.
