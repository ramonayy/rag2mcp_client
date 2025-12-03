import asyncio
from typing import Any, Dict

from fastmcp import FastMCP


class MCPState:
    def __init__(self):
        self._state: Dict[str, Any] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str, default: Any = None) -> Any:
        async with self._lock:
            return self._state.get(key, default)

    async def set(self, key: str, value: Any) -> None:
        async with self._lock:
            self._state[key] = value

    async def all(self) -> Dict[str, Any]:
        async with self._lock:
            return dict(self._state)  # Return a shallow copy


class ragMCP(FastMCP):
    def __init__(self, name: str, **kwargs):
        super().__init__(name, **kwargs)
        self.state = MCPState()  # attach your own global state manager