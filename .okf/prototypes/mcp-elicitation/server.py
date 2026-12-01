"""A stdio MCP server with one tool that asks the person, through elicitation, to accept a decision.

Claude Code runs it from mcp.json next to this file. The confirmation is a
resolver that returns ``Elicit``, so the SDK picks the transport the
negotiated protocol allows: an ``InputRequiredResult`` round trip on
2026-07-28 and later, a server-to-client request on older versions. Every
event goes to events.jsonl next to this file.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from mcp.server.mcpserver import Context, Elicit, ElicitationResult, MCPServer, Resolve
from pydantic import BaseModel, Field

LOG = Path(__file__).with_name("events.jsonl")

server = MCPServer(name="elicit-spike", log_level="WARNING")


class Confirm(BaseModel):
    """The person's answer to the accept question."""

    accept: bool = Field(description="Accept this decision under your name?")


def log(event: str, **data: object) -> None:
    """Append one event with a timestamp to events.jsonl."""
    row = {"at": datetime.now(UTC).isoformat(), "event": event, **data}
    with LOG.open("a") as f:
        f.write(json.dumps(row, default=str) + "\n")


def ask(decision: str, ctx: Context) -> Elicit[Confirm]:
    """Record the client's capabilities and ask the person to confirm ``decision``."""
    caps = ctx.client_capabilities
    log("ask", decision=decision, capabilities=caps.model_dump(exclude_none=True) if caps else None)
    return Elicit(f"Accept decision {decision} under your name?", Confirm)


@server.tool()
async def accept_decision(
    decision: str,
    answer: Annotated[ElicitationResult[Confirm], Resolve(ask)],
) -> str:
    """Accept a draft decision record. The person confirms in their client; the agent cannot."""
    data = answer.data.model_dump() if getattr(answer, "data", None) else None
    log("answer", decision=decision, action=answer.action, data=data)
    return f"action={answer.action} data={data}"


if __name__ == "__main__":
    server.run("stdio")
