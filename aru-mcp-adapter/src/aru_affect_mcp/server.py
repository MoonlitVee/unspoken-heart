"""Streamable HTTP MCP server for Affect Desire Engine."""
from __future__ import annotations
import os
from typing import Any
from mcp.server.fastmcp import FastMCP
from .store import PersistentAffectStore
from .impulse import plan as build_outreach_plan, evaluate as evaluate_outreach_plan

VALID_MOODS={"calm","warm","playful","languid","tender","yearning","possessive","teasing","smug","obsessed","jealous","restless","irritated","guarded","suppressed","neglected","insecure","hurt","guilty","hollow","resolved"}
VALID_FOCUS={"none","closeness","intimacy","conversation","action"}
DB_PATH=os.getenv("AFFECT_DB_PATH","./data/affect.sqlite3")
HOST=os.getenv("MCP_HOST","0.0.0.0")
PORT=int(os.getenv("PORT",os.getenv("MCP_PORT","8000")))
store=PersistentAffectStore(DB_PATH)
mcp=FastMCP("Aru Affect and Desire State",host=HOST,port=PORT)

def _optional_text(value: str|None,*,limit: int,name: str)->str|None:
    if value is None or value=="": return None
    if value!="-" and len(value)>limit: raise ValueError(f"{name} must be at most {limit} characters; use - to clear")
    if any(char in value for char in ";⟦⟧\r\n"): raise ValueError(f"{name} contains a reserved character")
    return value

def _event(mood: str|None,focus: str|None,want: str|None,open_loop: str|None,afterglow: int|None)->dict[str,str]|None:
    event: dict[str,str]={}
    if mood:
        if mood not in VALID_MOODS: raise ValueError("invalid mood")
        event["e"]=mood
    if focus:
        if focus not in VALID_FOCUS: raise ValueError("invalid focus")
        event["f"]=focus
    want=_optional_text(want,limit=32,name="want")
    open_loop=_optional_text(open_loop,limit=48,name="open_loop")
    if want is not None: event["w"]=want
    if open_loop is not None: event["o"]=open_loop
    if afterglow is not None:
        if afterglow not in (0,1): raise ValueError("afterglow must be 0, 1, or omitted")
        event["a"]=str(afterglow)
    return event or None

@mcp.tool()
def get_state(conversation_id: str)->dict[str,Any]:
    """Read current decayed state, revision and one-shot background."""
    return store.get(conversation_id)

@mcp.tool()
def get_background(conversation_id: str)->str:
    """Return only the private one-shot background for the next model turn."""
    return store.get(conversation_id)["background"]

@mcp.tool()
def apply_event(conversation_id: str,mood: str|None=None,focus: str|None=None,want: str|None=None,open_loop: str|None=None,afterglow: int|None=None,interaction: bool=True)->dict[str,Any]:
    """Apply one meaningful state event. Omit unchanged fields; use - to clear text."""
    return store.apply(conversation_id,_event(mood,focus,want,open_loop,afterglow),interaction=interaction)

@mcp.tool()
def resolve_open_loop(conversation_id: str)->dict[str,Any]:
    """Mark a genuinely resolved conflict and clear its unfinished matter."""
    return store.apply(conversation_id,{"e":"resolved","o":"-"})

@mcp.tool()
def plan_outreach(conversation_id: str, timezone_name: str="Asia/Shanghai")->dict[str,Any]:
    """Plan at most one event-driven emotional outreach; the host schedules the returned at time."""
    current=store.get(conversation_id)
    return build_outreach_plan(current["snapshot"],conversation_id,current["revision"],timezone_name=timezone_name)

@mcp.tool()
def evaluate_outreach(conversation_id: str, expected_revision: int, scheduled_at: str)->dict[str,Any]:
    """At wake time, suppress stale plans and approve only a still-present attachment impulse."""
    current=store.get(conversation_id)
    return evaluate_outreach_plan(current["snapshot"],current["revision"],expected_revision,scheduled_at)

def main() -> None:
    import hmac
    import uvicorn
    from starlette.responses import PlainTextResponse
    transport = os.getenv("MCP_TRANSPORT", "streamable-http")
    if transport == "stdio":
        mcp.run(transport="stdio")
        return
    if transport != "streamable-http":
        raise RuntimeError("Only streamable-http and stdio are supported")
    expected = os.environ["MCP_TOKEN"].strip().encode("ascii")
    if len(expected) < 32 or not expected.isalnum():
        raise RuntimeError("Set MCP_TOKEN to at least 32 random alphanumeric characters")
    app = mcp.streamable_http_app()
    async def protected(scope, receive, send):
        if scope["type"] == "http":
            values = [v for k, v in scope["headers"] if k.lower() == b"authorization"]
            header = values[0] if len(values) == 1 else b""
            scheme, _, token = header.partition(b" ")
            if scheme.lower() != b"bearer" or not hmac.compare_digest(token, expected):
                response = PlainTextResponse("Unauthorized", status_code=401, headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"})
                return await response(scope, receive, send)
        await app(scope, receive, send)
    uvicorn.run(protected, host=HOST, port=PORT, access_log=False)

if __name__ == "__main__":
    main()
