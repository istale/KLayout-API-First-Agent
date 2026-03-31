"""Build the LangGraph state graph for KLayout API-First Agent."""

from langgraph.graph import StateGraph, END

from app.graph.state import GraphState, create_initial_state
from app.graph import nodes, edges
from app.tools.klayout_session_tools import KLayoutSessionTools


def build_graph(tools: KLayoutSessionTools = None) -> StateGraph:
    """Build and compile the LangGraph state machine.
    
    Args:
        tools: KLayoutSessionTools instance for actual operations.
              If None, uses the default stub implementation.
              
    Returns:
        Compiled StateGraph ready for execution.
    """
    graph = StateGraph(GraphState)
    
    # Add all nodes
    graph.add_node("normalize_request", nodes.node_normalize_request)
    graph.add_node("classify_task_type", nodes.node_classify_task_type)
    graph.add_node("get_context", lambda s: nodes.node_get_context(s, tools))
    graph.add_node("decide_selection_needed", nodes.node_decide_selection_needed)
    graph.add_node("get_selection", lambda s: nodes.node_get_selection(s, tools))
    graph.add_node("plan_api_action", nodes.node_plan_api_action)
    graph.add_node("detect_violation", nodes.node_detect_native_syntax_violation)
    graph.add_node("check_tool_authority", nodes.node_check_tool_authority)
    graph.add_node("detect_capability_gap", nodes.node_detect_capability_gap)
    graph.add_node("interrupt_for_approval", nodes.node_interrupt_for_approval)
    graph.add_node("execute_tool", lambda s: nodes.node_execute_tool(s, tools))
    graph.add_node("finalize_response", nodes.node_finalize_response)
    graph.add_node("script_generation_response", nodes.node_script_generation_response)
    
    # Set entry point
    graph.set_entry_point("normalize_request")
    
    # Edge: normalize -> classify
    graph.add_edge("normalize_request", "classify_task_type")
    
    # Conditional edge: classify -> (get_context | finalize)
    graph.add_conditional_edges(
        "classify_task_type",
        edges.route_after_classify,
        {
            "get_context": "get_context",
            "finalize_response": "finalize_response",
        }
    )
    
    # Edge: get_context -> decide_selection_needed
    graph.add_edge("get_context", "decide_selection_needed")
    
    # Conditional edge: decide_selection_needed -> (get_selection | plan_api_action)
    graph.add_conditional_edges(
        "decide_selection_needed",
        edges.route_selection,
        {
            "get_selection": "get_selection",
            "plan_api_action": "plan_api_action",
        }
    )
    
    # Edge: get_selection -> plan_api_action
    graph.add_edge("get_selection", "plan_api_action")
    
    # Edge: plan_api_action -> detect_violation
    graph.add_edge("plan_api_action", "detect_violation")
    
    # Conditional edge: detect_violation -> (finalize | check_authority)
    graph.add_conditional_edges(
        "detect_violation",
        edges.route_after_violation,
        {
            "finalize_response": "finalize_response",
            "check_tool_authority": "check_tool_authority",
        }
    )
    
    # Conditional edge: check_authority -> (finalize | detect_gap)
    graph.add_conditional_edges(
        "check_tool_authority",
        edges.route_after_authority,
        {
            "finalize_response": "finalize_response",
            "detect_capability_gap": "detect_capability_gap",
        }
    )
    
    # Conditional edge: detect_capability_gap -> (finalize | interrupt | execute)
    graph.add_conditional_edges(
        "detect_capability_gap",
        edges.route_after_gap,
        {
            "finalize_response": "finalize_response",
            "interrupt_for_approval": "interrupt_for_approval",
            "execute_tool": "execute_tool",
        }
    )
    
    # Conditional edge: interrupt_for_approval -> (execute | finalize)
    graph.add_conditional_edges(
        "interrupt_for_approval",
        edges.route_after_approval,
        {
            "execute_tool": "execute_tool",
            "finalize_response": "finalize_response",
        }
    )
    
    # Edge: execute_tool -> finalize_response
    graph.add_edge("execute_tool", "finalize_response")
    
    # Conditional edge: finalize_response based on task type
    graph.add_conditional_edges(
        "finalize_response",
        edges.route_finalize,
        {
            "script_generation_response": "script_generation_response",
            "finalize_response": END,
        }
    )
    
    # Edge: script_generation_response -> END
    graph.add_edge("script_generation_response", END)
    
    return graph.compile()


def create_agent(tools: KLayoutSessionTools = None):
    """Factory function to create a runnable agent.
    
    Args:
        tools: Optional KLayoutSessionTools instance
        
    Returns:
        A compiled graph that can be invoked with a user request
    """
    compiled_graph = build_graph(tools)
    
    def run(user_request: str):
        """Run the agent with a user request."""
        initial_state = create_initial_state(user_request)
        result = compiled_graph.invoke(initial_state)
        return result
    
    return run
