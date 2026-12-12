# Agentic Todo App

Minimal Python todo application with two synced modes backed by browser `localStorage`:

- **Manual Mode**: Add, toggle complete, and delete todos directly in the UI.
- **Agentic Mode (Prompt)**: Manage todos via natural-language prompts powered by a LangChain reactive agent (`create_agent`) with `list_todos`, `add_todo`, `update_todo`, and `delete_todo` tools.

## Run

Ensure `GEMINI_API_KEY` is set in the root `.env` file (`../.env`), then run:

```bash
uv run python agentic-todoapp/app.py
```

Open http://127.0.0.1:8000 in your browser.

## API

### `POST /api/agent`

Runs the LangChain todo agent against the client's current `localStorage` todo list.

**Request JSON:**
```json
{
  "prompt": "Add buy milk and mark #1 done",
  "todos": [{ "id": 1, "text": "Finish homework", "done": false }]
}
```

**Response JSON:**
```json
{
  "reply": "Added 'buy milk' and marked #1 as done.",
  "todos": [
    { "id": 1, "text": "Finish homework", "done": true },
    { "id": 2, "text": "buy milk", "done": false }
  ],
  "tool_calls": [
    { "name": "add_todo", "args": { "text": "buy milk" } },
    { "name": "update_todo", "args": { "todo_id": 1, "done": true } }
  ]
}
```
