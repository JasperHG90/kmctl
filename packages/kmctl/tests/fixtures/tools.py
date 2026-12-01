"""Call a tool of kmctl's MCP server in-process, as an agent would, without starting ``kmctl mcp``."""

import asyncio
import json
from typing import Any

from kmctl.mcp_server import server


def tool(name: str, **arguments: Any) -> Any:
    """The JSON tool ``name`` returns for ``arguments``.

    Raises
    ------
    mcp.server.mcpserver.exceptions.ToolError
        When the tool refuses the call, with ``refused: REASON`` in its message.
    """
    result = asyncio.run(server.call_tool(name, arguments))
    return json.loads(result.content[0].text)
