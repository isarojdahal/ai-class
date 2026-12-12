import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
load_dotenv(ROOT_DIR / ".env", override=True)

API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def extract_text(message) -> str:
    text = getattr(message, "text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()
    content = getattr(message, "content", "")
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [p.get("text", "") for p in content if isinstance(p, dict) and p.get("text")]
        return "\n".join(parts).strip()
    return str(content)


def run_todo_agent(prompt: str, todos: list[dict]) -> dict:
    if not API_KEY or API_KEY == "your-gemini-api-key-here":
        raise ValueError("Set a valid GEMINI_API_KEY in .env")

    state = [
        {"id": int(t["id"]), "text": str(t["text"]), "done": bool(t.get("done", False))}
        for t in todos
    ]

    @tool
    def list_todos() -> list[dict]:
        """List all current todo items with their id, text, and done status."""
        return state

    @tool
    def add_todo(text: str) -> dict:
        """Add a new todo item with the given text."""
        next_id = max((t["id"] for t in state), default=0) + 1
        item = {"id": next_id, "text": text.strip(), "done": False}
        state.append(item)
        return item

    @tool
    def update_todo(todo_id: int, text: str | None = None, done: bool | None = None) -> dict:
        """Update an existing todo item's text and/or done status by todo_id."""
        for item in state:
            if item["id"] == todo_id:
                if text is not None:
                    item["text"] = text.strip()
                if done is not None:
                    item["done"] = done
                return item
        return {"error": f"Todo with id {todo_id} not found"}

    @tool
    def delete_todo(todo_id: int) -> str:
        """Delete a todo item by its todo_id."""
        for i, item in enumerate(state):
            if item["id"] == todo_id:
                removed = state.pop(i)
                return f"Deleted todo {todo_id}: {removed['text']}"
        return f"Todo with id {todo_id} not found"

    model = ChatGoogleGenerativeAI(model=MODEL_NAME, api_key=API_KEY)
    agent = create_agent(
        model=model,
        tools=[list_todos, add_todo, update_todo, delete_todo],
        system_prompt=(
            "You are a concise todo-list assistant. "
            "Use the provided tools to list, add, update, or delete todos based on the user's request. "
            "If you need todo IDs before updating or deleting, call list_todos first. "
            "Reply briefly summarizing what you changed."
        ),
    )

# add cooking nepali food.
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
    messages = result["messages"]

    tool_calls = []
    for msg in messages:
        for tc in getattr(msg, "tool_calls", None) or []:
            tool_calls.append({"name": tc["name"], "args": tc["args"]})

    return {
        "reply": extract_text(messages[-1]),
        "todos": state,
        "tool_calls": tool_calls,
    }


class TodoHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            html = (BASE_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/agent":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length) or b"{}")
            prompt = str(data.get("prompt", "")).strip()
            todos = data.get("todos", [])
            if not prompt:
                self._send_json(400, {"error": "Prompt is required"})
                return
            result = run_todo_agent(prompt, todos)
            self._send_json(200, result)
        except Exception as exc:
            self._send_json(500, {"error": str(exc)})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), TodoHandler)
    print(f"Agentic Todo App running at http://127.0.0.1:{port}")
    server.serve_forever()
