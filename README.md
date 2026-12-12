# ai-class-2

## Notebooks

- `LangChain_Basics.ipynb`: Basic Gemini chat and tool-calling examples with LangChain.
- `LangChain_Agent.ipynb`: Simple LangChain agent using `create_agent` and `ChatGoogleGenerativeAI`.
- `LangChain_Pipeline_Example.ipynb`: Two-step LCEL pipeline (`summary_chain` -> `actions_chain`) that summarizes meeting notes and extracts action items.
- `LangGraph_Usecase_Example.ipynb`: Stateful LangGraph support ticket router with conditional edges (`classify_ticket` -> `handle_billing` / `handle_technical` / `handle_general`).
- `Reactive_vs_Manual.ipynb`: Side-by-side comparison of a LangChain reactive agent (`create_agent`) and manual tool calling (`bind_tools` + explicit tool execution).

## Apps

- `agentic-todoapp/`: Minimal two-tab Python todo app (Manual Mode + LangChain Agentic Prompt Mode) backed by browser `localStorage`. Run with `uv run python agentic-todoapp/app.py`.
- `agentic-ecommerce/`: Minimal Python ecommerce storefront (manual cart/quantity/dummy payment + top-right navbar AI Chat using LangChain tools) backed by browser `localStorage`. Run with `uv run python agentic-ecommerce/app.py`.

## Environment Setup

Add your Gemini API key to `.env`:

```env
GEMINI_API_KEY=your-gemini-api-key
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your-langsmith-api-key
LANGSMITH_PROJECT=agentic-ecommerce
LANGFUSE_SECRET_KEY=your-langfuse-secret-key
LANGFUSE_PUBLIC_KEY=your-langfuse-public-key
LANGFUSE_BASE_URL=http://localhost:3000
```
