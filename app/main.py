"""Main entry point for KLayout API-First Agent (電路守門員).

This module provides a simple CLI interface to run the agent.
"""

import sys
from typing import Optional

from app.graph.build_graph import build_graph, create_agent
from app.graph.state import create_initial_state
from app.tools.klayout_session_tools import KLayoutSessionTools
from app.models.prompts import SYSTEM_PROMPT


def run_agent(
    user_request: str,
    tools: Optional[KLayoutSessionTools] = None,
    stream: bool = False,
):
    """Run the agent with a user request.
    
    Args:
        user_request: The user's request string
        tools: Optional KLayoutSessionTools instance
        stream: Whether to stream output (not yet implemented)
        
    Returns:
        The final response from the agent
    """
    if tools is None:
        tools = KLayoutSessionTools()
    
    # Build the graph
    graph = build_graph(tools)
    
    # Create initial state
    initial_state = create_initial_state(user_request)
    
    # Run the graph
    result = graph.invoke(initial_state)
    
    return result.get("final_response", "No response generated.")


def main():
    """CLI entry point."""
    if len(sys.argv) < 2:
        print("Usage: python -m app.main \"<your request>\"")
        print("\nExamples:")
        print('  python -m app.main "幫我看目前選到的 polygon"')
        print('  python -m app.main "幫我刪掉目前選到的 shape"')
        print('  python -m app.main "幫我寫一段 pya 範例列出所有 cell"')
        sys.exit(1)
    
    user_request = sys.argv[1]
    
    print(f"\n{'='*60}")
    print(f"電路守門員 (KLayout API-First Agent)")
    print(f"{'='*60}")
    print(f"\n使用者請求：{user_request}\n")
    print("執行中...\n")
    
    response = run_agent(user_request)
    
    print(f"回應：\n{response}\n")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
