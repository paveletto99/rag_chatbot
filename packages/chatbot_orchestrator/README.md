# Chatbot orchestration package

The HTTP API compiles the base LangGraph with a placeholder prompt and the configured checkpointer. The gateway worker retains a separate LangChain agent across requests. It initializes live models with `init_chat_model` and keeps each conversation's history in memory while the worker is running.

The offline gateway fixture exercises tool calls with synthetic documents. Document ingestion and production retrieval belong to an external MCP service.

See the [configuration reference](../../docs/07_configuration_reference.md) for TOML settings and model credentials.
