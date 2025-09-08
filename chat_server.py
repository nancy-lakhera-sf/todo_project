from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
import os, asyncio, json
from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.sse import sse_client
import openai  # ✅ SDK 0.28.1
import uvicorn
from contextlib import AsyncExitStack, asynccontextmanager

# Load .env
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
MCP_URL = "http://localhost:3001/sse"  # make sure your mcp_server uses mcp.sse_app()

# OpenAI 0.28.1 setup
openai.api_key = OPENAI_API_KEY

# Globals
exit_stack: AsyncExitStack | None = None
session: ClientSession | None = None
tool_defs: List[Dict[str, Any]] = []

@asynccontextmanager
async def lifespan(app: FastAPI):
    global session, tool_defs, exit_stack
    try:
        exit_stack = AsyncExitStack()
        # Connect to MCP via SSE
        read_stream, write_stream= await exit_stack.enter_async_context(sse_client(MCP_URL))
        session = await exit_stack.enter_async_context(ClientSession( read_stream, write_stream))
        await session.initialize()

        tools_response = await session.list_tools()
        tool_defs = [{
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": t.inputSchema or {"type": "object", "properties": {}}
            }
        } for t in tools_response.tools]

        yield
    finally:
        if exit_stack:
            await exit_stack.aclose()
        session = None
        tool_defs = []

# FastAPI app
app = FastAPI(title="Chat (OpenAI + MCP via SSE)", lifespan=lifespan)

class ChatRequest(BaseModel):
    messages: List[Dict[str, Any]]

@app.post("/chat")
async def chat(req: ChatRequest):
    if not session or not tool_defs:
        raise HTTPException(status_code=500, detail="MCP not initialized")

    try:
        # OpenAI v0.28.1 call
        resp = openai.ChatCompletion.create(
            model=OPENAI_MODEL,
            messages=req.messages,
            tools=tool_defs,
        )
        msg = resp["choices"][0]["message"]

        # If OpenAI asked to call tools, execute via MCP session
        if msg.get("tool_calls"):
            results = await asyncio.gather(*[
                session.call_tool(
                    name=tc["function"]["name"],
                    arguments=json.loads(tc["function"]["arguments"] or "{}"),
                ) for tc in msg["tool_calls"]
            ])
            # normalize outputs
            out = []
            for r in results:
                if hasattr(r, "model_dump"):
                    out.append(r.model_dump())
                else:
                    out.append(r if isinstance(r, (dict, list, str, int, float, bool, type(None))) else str(r))
            return {"tool_results": out}

        return {"reply": msg.get("content")}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "_main_":
    uvicorn.run("chat_server:app", host="127.0.0.1", port=7000, reload=True)

