import asyncio
from workflows.orchestrator import NotionOrchestrator
from loguru import logger
import sys


# Configure logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/notion_agents.log",
    rotation="500 MB",
    retention="10 days",
    level="DEBUG"
)


async def main():
    """Main entry point for the Notion MCP Agents system."""
    
    logger.info("=" * 60)
    logger.info("Notion MCP AI Agents System")
    logger.info("=" * 60)
    
    # Initialize orchestrator
    orchestrator = NotionOrchestrator()
    
    # Example tasks
    example_tasks = [
        {
            "description": "Search for project templates and create a new Q4 planning page",
            "task": "Search for project templates and create a new Q4 planning page",
            "context": {}
        },
        {
            "description": "Find all pages with status 'In Progress' and update them to 'Review'",
            "task": "Search for pages with status 'In Progress' and update their status to 'Review'",
            "context": {}
        },
        {
            "description": "Get workspace information and list all users",
            "task": "Get the current workspace information and list all users",
            "context": {}
        },
        {
            "description": "Search meeting notes from last week and create a summary",
            "task": "Search for meeting notes from last week, analyze them, and create a summary page",
            "context": {}
        }
    ]
    
    # Interactive mode
    print("\n🤖 Notion MCP Agents - Interactive Mode")
    print("=" * 60)
    print("\nExample tasks:")
    for i, task in enumerate(example_tasks, 1):
        print(f"{i}. {task['description']}")
    
    print("\nOptions:")
    print("  - Enter a number (1-4) to run an example task")
    print("  - Enter your own task description")
    print("  - Type 'exit' to quit")
    print("=" * 60)
    
    while True:
        try:
            user_input = input("\n💬 Enter task: ").strip()
            
            if user_input.lower() in ['exit', 'quit', 'q']:
                logger.info("Exiting...")
                break
            
            if not user_input:
                continue
            
            # Check if it's a number for example tasks
            if user_input.isdigit():
                task_num = int(user_input)
                if 1 <= task_num <= len(example_tasks):
                    selected_task = example_tasks[task_num - 1]
                    task = selected_task["task"]
                    context = selected_task["context"]
                else:
                    print(f"❌ Invalid task number. Choose 1-{len(example_tasks)}")
                    continue
            else:
                task = user_input
                context = {}
            
            # Execute task
            print(f"\n🚀 Executing: {task}")
            print("⏳ Processing...\n")
            
            result = await orchestrator.execute(task, context)
            
            # Display results
            print("\n" + "=" * 60)
            print("📊 RESULTS")
            print("=" * 60)
            print(f"\n✅ Success: {result.get('success', False)}")
            print(f"\n📝 Summary:\n{result.get('summary', 'No summary available')}")
            
            if result.get('all_results'):
                print(f"\n🔄 Agent Actions Performed: {len(result['all_results'])}")
                for i, action in enumerate(result['all_results'], 1):
                    print(f"  {i}. {action['agent']}: {action['result']['message']}")
            
            print("=" * 60)
            
        except KeyboardInterrupt:
            logger.info("\nInterrupted by user")
            break
        except Exception as e:
            logger.error(f"Error: {e}")
            print(f"\n❌ Error: {e}")


async def run_example():
    """Run a simple example task."""
    orchestrator = NotionOrchestrator()
    
    task = "Search for pages about 'project alpha' and create a summary"
    
    logger.info(f"Running example task: {task}")
    result = await orchestrator.execute(task)
    
    logger.info("=" * 60)
    logger.info("RESULTS")
    logger.info("=" * 60)
    logger.info(f"Success: {result.get('success')}")
    logger.info(f"Summary: {result.get('summary')}")
    logger.info("=" * 60)


if __name__ == "__main__":
    try:
        # Run interactive mode
        asyncio.run(main())
        
        # Or run a single example
        # asyncio.run(run_example())
        
    except KeyboardInterrupt:
        logger.info("Application stopped by user")
    except Exception as e:
        logger.error(f"Application error: {e}")
        sys.exit(1)