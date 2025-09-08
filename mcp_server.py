from typing import List, Dict, Any
from fastapi import FastAPI
from mcp.server.fastmcp import FastMCP
import httpx, uuid, uvicorn

TODO_API_URL = "http://127.0.0.1:3000"

# Initialize MCP
mcp = FastMCP("mcp_server")

# Create FastAPI app
app = FastAPI()


# ---- Tools ----
@mcp.tool()
async def create_todo(title: str, description: str = ""):
    """Create a new TODO with a title and optional description."""
    todo = {"id": str(uuid.uuid4()), "title": title, "description": description, "status": "pending"}
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{TODO_API_URL}/todos", json=todo)
        r.raise_for_status()
        return r.json()

@mcp.tool()
async def get_todos():
    """Retrieve all TODOs from the API."""
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{TODO_API_URL}/todos")
        r.raise_for_status()
        return r.json()

@mcp.tool()
async def get_todo(todo_id: str):
    """Retrieve a specific TODO by its ID."""
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{TODO_API_URL}/todos/{todo_id}")
        if r.status_code == 404:
            return {"error": f"Todo {todo_id} not found"}
        r.raise_for_status()
        return r.json()

@mcp.tool()
async def update_todo(todo_id: str, title: str, description: str = "", status: str = "pending"):
    """Update a TODO's title, description, and status using its ID."""
    payload = {"id": todo_id, "title": title, "description": description, "status": status}
    async with httpx.AsyncClient() as client:
        r = await client.put(f"{TODO_API_URL}/todos/{todo_id}", json=payload)
        if r.status_code == 404:
            return {"error": f"Todo {todo_id} not found"}
        r.raise_for_status()
        return r.json()

@mcp.tool()
async def delete_todo(todo_id: str):
    """Delete a TODO by its ID."""
    async with httpx.AsyncClient() as client:
        r = await client.delete(f"{TODO_API_URL}/todos/{todo_id}")
        if r.status_code == 404:
            return {"error": f"Todo {todo_id} not found"}
        r.raise_for_status()
        return r.json() if r.headers.get("content-type","").startswith("application/json") else {"ok": True}

# Mount the SSE endpoint at root
app.mount("/", mcp.sse_app())

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=3001, log_level="info")
