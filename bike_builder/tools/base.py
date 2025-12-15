"""Base interfaces for bike builder tools."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, TypeVar, Generic
from pydantic import BaseModel


class ToolInput(BaseModel):
    """Base class for tool input schemas."""
    pass


class ToolOutput(BaseModel):
    """Base class for tool output schemas."""
    pass


InputType = TypeVar('InputType', bound=ToolInput)
OutputType = TypeVar('OutputType', bound=ToolOutput)


class BaseTool(ABC, Generic[InputType, OutputType]):
    """Base class for all bike builder calculation tools."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the tool name."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Return the tool description."""
        pass
    
    @abstractmethod
    async def execute(self, input_data: InputType) -> OutputType:
        """Execute the tool with the given input data."""
        pass
    
    def validate_input(self, input_data: Dict[str, Any]) -> InputType:
        """Validate and parse input data."""
        # This will be implemented by concrete tools using their specific input schemas
        raise NotImplementedError("Subclasses must implement validate_input")


class ToolRegistry:
    """Registry for managing available tools."""
    
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}
    
    def register(self, tool: BaseTool) -> None:
        """Register a tool in the registry."""
        self._tools[tool.name] = tool
    
    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get a tool by name."""
        return self._tools.get(name)
    
    def list_tools(self) -> Dict[str, str]:
        """List all registered tools with their descriptions."""
        return {name: tool.description for name, tool in self._tools.items()}
    
    def get_all_tools(self) -> Dict[str, BaseTool]:
        """Get all registered tools."""
        return self._tools.copy()