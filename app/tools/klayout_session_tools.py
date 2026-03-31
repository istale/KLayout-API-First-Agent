"""KLayout Session Tools - Adapter Interface.

This module provides the tool interface for interacting with a live
KLayout session through the TCP server bridge (klayout_gui_tcp_server.py).

All tools return deterministic JSON responses with source_of_truth
to ensure consistent state tracking.
"""

from typing import Optional, Dict, Any, List
import json


class KLayoutSessionTools:
    """Adapter for KLayout live session operations.
    
    This is a stub implementation that returns mock data.
    In production, these would call the actual KLayout TCP server.
    """
    
    def __init__(self, session_id: str = None):
        self.session_id = session_id or "mock_session_001"
        self._connected = True
    
    def _ok_response(self, **kwargs) -> Dict[str, Any]:
        """Build a standard success response."""
        return {
            "ok": True,
            "source_of_truth": "klayout_live_session",
            "session_id": self.session_id,
            **kwargs,
        }
    
    def _error_response(self, error: str, **kwargs) -> Dict[str, Any]:
        """Build a standard error response."""
        return {
            "ok": False,
            "error": error,
            "source_of_truth": "klayout_live_session",
            "session_id": self.session_id,
            **kwargs,
        }
    
    # =====================================================================
    # Read-only tools
    # =====================================================================
    
    def klayout_session_get_context(self) -> Dict[str, Any]:
        """Get the current KLayout live session context.
        
        Returns:
            dict with session info including:
            - title: current cell name
            - mode_name: current tool mode
            - mode_names: available modes
            - active_cellview_index: index of active cellview
            - current_layer: current layer as "layer/datatype"
            - selection_size: number of selected shapes
        """
        return self._ok_response(
            title="TOP",
            mode_name="select",
            mode_names=["select", "move", "ruler", "zoom"],
            active_cellview_index=0,
            current_layer="1/0",
            selection_size=0,
        )
    
    def klayout_session_get_selection(
        self,
        include_geometry: bool = False,
    ) -> Dict[str, Any]:
        """Get the current selection in the live session.
        
        Args:
            include_geometry: If True, include bbox and shape details
            
        Returns:
            dict with selection_count and items list
        """
        # Mock selection data
        items = []
        if include_geometry:
            items = [
                {
                    "selection_id": "sel_001",
                    "shape_type": "polygon",
                    "layer": "2/0",
                    "bbox_dbu": [0, 0, 1200, 800],
                    "cell_name": "TOP",
                },
                {
                    "selection_id": "sel_002",
                    "shape_type": "box",
                    "layer": "3/0",
                    "bbox_dbu": [100, 100, 500, 500],
                    "cell_name": "TOP",
                },
            ]
        
        return self._ok_response(
            selection_count=len(items),
            items=items,
        )
    
    def klayout_session_query_shapes(
        self,
        layer: str = None,
        shape_type: str = None,
        cell: str = None,
    ) -> Dict[str, Any]:
        """Query shapes matching criteria in the current session.
        
        Args:
            layer: Filter by layer in "layer/datatype" format
            shape_type: Filter by shape type (polygon, box, path, text)
            cell: Filter by cell name
            
        Returns:
            dict with matched shapes
        """
        # Mock query results
        return self._ok_response(
            query={"layer": layer, "shape_type": shape_type, "cell": cell},
            shapes=[
                {
                    "shape_id": "shape_001",
                    "shape_type": "polygon",
                    "layer": layer or "1/0",
                    "bbox_dbu": [0, 0, 1000, 600],
                    "cell_name": cell or "TOP",
                },
            ],
            total_count=1,
        )
    
    def klayout_session_describe_shape(
        self,
        selection_id: str,
    ) -> Dict[str, Any]:
        """Get detailed description of a selected shape.
        
        Args:
            selection_id: The selection ID returned from get_selection
            
        Returns:
            dict with shape details
        """
        return self._ok_response(
            selection_id=selection_id,
            shape_type="polygon",
            layer="2/0",
            bbox_dbu=[0, 0, 1200, 800],
            cell_name="TOP",
            vertices=[
                [0, 0],
                [1200, 0],
                [1200, 800],
                [0, 800],
            ],
            area_dbu=960000,
            perimeter_dbu=4000,
        )
    
    # =====================================================================
    # Edit tools (high-risk, require approval)
    # =====================================================================
    
    def klayout_session_move_selection(
        self,
        dx: int,
        dy: int,
        selection_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Move the current selection by delta in database units.
        
        Args:
            dx: Delta X in database units
            dy: Delta Y in database units
            selection_ids: Optional list of specific selection IDs to move.
                          If None, moves all selected.
                          
        Returns:
            dict with move result
        """
        return self._ok_response(
            action="move_selection",
            dx=dx,
            dy=dy,
            moved_count=len(selection_ids) if selection_ids else 1,
            affected_layer="current",
        )
    
    def klayout_session_copy_selection_to_layer(
        self,
        target_layer: str,
        selection_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Copy the current selection to a different layer.
        
        Args:
            target_layer: Target layer in "layer/datatype" format
            selection_ids: Optional list of specific selection IDs to copy.
                          If None, copies all selected.
                          
        Returns:
            dict with copy result
        """
        return self._ok_response(
            action="copy_to_layer",
            target_layer=target_layer,
            copied_count=len(selection_ids) if selection_ids else 1,
        )
    
    def klayout_session_merge_selection(
        self,
        selection_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Merge the selected shapes into a single polygon.
        
        Args:
            selection_ids: Optional list of specific selection IDs to merge.
                         If None, merges all selected.
                         
        Returns:
            dict with merge result
        """
        return self._ok_response(
            action="merge_selection",
            merged_count=len(selection_ids) if selection_ids else 2,
            resulting_shape_type="polygon",
        )
    
    def klayout_session_delete_selection(
        self,
        selection_ids: List[str] = None,
    ) -> Dict[str, Any]:
        """Delete the current selection from the layout.
        
        Args:
            selection_ids: Optional list of specific selection IDs to delete.
                          If None, deletes all selected.
                          
        Returns:
            dict with delete result
        """
        return self._ok_response(
            action="delete_selection",
            deleted_count=len(selection_ids) if selection_ids else 1,
            destructive=True,
        )


class MockKLayoutSessionTools(KLayoutSessionTools):
    """Mock version that can be configured with custom responses for testing."""
    
    def __init__(self, session_id: str = None, mock_responses: Dict[str, Any] = None):
        super().__init__(session_id)
        self.mock_responses = mock_responses or {}
    
    def _ok_response(self, **kwargs) -> Dict[str, Any]:
        if self.mock_responses:
            return self.mock_responses.get("ok_response", kwargs)
        return super()._ok_response(**kwargs)
