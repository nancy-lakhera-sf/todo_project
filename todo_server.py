from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import uuid

app = FastAPI(title="TODO API")

class Todo(BaseModel):
    id: str
    title: str
    description: str = ""
    status: str = "pending"

todos: List[Todo] = []

@app.post("/todos")
def create_todo(todo: Todo):
    todos.append(todo)
    return todo

@app.get("/todos")
def get_all_todos():
    return todos

@app.get("/todos/{todo_id}")
def get_todo_by_id(todo_id: str):
    for todo in todos:
        if todo.id == todo_id:
            return todo
    raise HTTPException(status_code=404, detail="Todo not found")

@app.put("/todos/{todo_id}")
def update_todo(todo_id: str, updated_todo: Todo):
    for idx, todo in enumerate(todos):
        if todo.id == todo_id:
            todos[idx] = updated_todo
            return updated_todo
    raise HTTPException(status_code=404, detail="Todo not found")

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: str):
    for idx, todo in enumerate(todos):
        if todo.id == todo_id:
            deleted = todos.pop(idx)
            return deleted
    raise HTTPException(status_code=404, detail="Todo not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=3000)
