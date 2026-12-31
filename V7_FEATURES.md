# V7: conversational assistant
Chat page with history, multiple chats, confirmed clear, copy, and tool-calculated answers. Demo mode without a key (rule-based, no context).

## Setup
Windows PowerShell:
    $env:LLM_API_KEY="your-key"
    streamlit run app.py
macOS/Linux: `export LLM_API_KEY=your-key`. Or put `LLM_API_KEY = "your-key"` in `.streamlit/secrets.toml`. `.env` files are not loaded automatically.
Defaults: `LLM_PROVIDER=anthropic`, model `claude-sonnet-5-6`. For an OpenAI-compatible service set `LLM_PROVIDER=openai`, `LLM_MODEL` (must support tool calling) and, if not OpenAI, `LLM_BASE_URL`. API use is billed by the provider.
