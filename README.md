# ai-class-2

## Notebooks

- `LangChain_Basics.ipynb`: Basic Gemini chat and tool-calling examples with LangChain.
- `LangChain_Agent.ipynb`: Simple LangChain agent using `create_agent` and `ChatGoogleGenerativeAI`.
- `LangChain_Pipeline_Example.ipynb`: Two-step LCEL pipeline (`summary_chain` -> `actions_chain`) that summarizes meeting notes and extracts action items.
- `LangGraph_Usecase_Example.ipynb`: Stateful LangGraph support ticket router with conditional edges (`classify_ticket` -> `handle_billing` / `handle_technical` / `handle_general`).

## Environment Setup

Add your Gemini API key to `.env`:

```env
GEMINI_API_KEY=your-gemini-api-key
```
