# System architecture

The web UI sends chat requests to FastAPI. The API compiles the base LangGraph once at startup and uses its configured checkpointer to keep conversations separate.

The desktop coordinator submits tasks to the host gateway. The gateway keeps a Python worker and compiled LangChain agent running across turns. The agent's in-memory checkpointer separates conversations by tenant, agent and thread. The gateway commits each completed reply to the task output ledger.

Document indexing and retrieval belong to an external MCP service. The offline harness uses synthetic documents for local tests.

See the [chatbot architecture](./03_chatbot_architecture.md) and [configuration reference](./07_configuration_reference.md).
