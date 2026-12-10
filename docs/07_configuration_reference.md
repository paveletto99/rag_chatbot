# Creating the chatbot API `.env` files

## Harness and chatbot TOML settings

The gateway worker reads `[harness]` and `[[retrieval.documents]]` from [gateway.example.toml](../packages/chatbot_orchestrator/gateway.example.toml) for offline fixture retrieval.

[gateway.gemini.toml](../packages/chatbot_orchestrator/gateway.gemini.toml) selects Gemini 3 Flash for plain text questions. Put the API key on one line in `~/.config/rag-chatbot/gemini-api-key` with file mode `0600`. The desktop's `--gemini` launcher supplies the key file to the gateway. Keep the key outside TOML and the repository.

The gateway keeps one compiled agent in its Python worker and isolates conversation history by thread. Restart the gateway to reload the harness configuration or model credentials.

The chatbot API can read an optional `[chatbot]` table from the file pointed to by `CHATBOT_CONFIG_FILE`. Existing `CHATBOT_*` environment variables override the file. The API still gets its database settings and credentials from its existing service configuration.

```toml
[chatbot]
model_name = "my-tool-capable-model"
provider_name = "openai"
model_temperature = 0.0
saver_backend = "memory"
storer_backend = "memory"
```

## Existing service environment files

The Docker Compose setup uses multiple service-specific environment files. Each service should have its own `.env` file, created from that service’s corresponding `*.env.dist` template. We can document the files one by one; this section covers the chatbot API. Its environment file must be named `.env`, not `api.env`.

From the envs/ directory, copy each template that you need with the following command:

```bash
cp .env.dist .env
```

For specific services, like *postgres*, you should add the name before `.env.dist` and at the start of the name of the new file.

Then edit `.env` and configure the values for your setup.

**PLEASE** keep secrets such as API keys, database passwords, and such in the local `.env` file, and do not commit that file to version control.

## API configuration

```dotenv


CHATBOT_MODEL_NAME="llama3.1:8b"
CHATBOT_PROVIDER_NAME="ollama"
CHATBOT_MODEL_TEMPERATURE=0.8

CHATBOT_USE_RESPONSES_API=False
CHATBOT_OPENAI_OUTPUT_VERSION=""
CHATBOT_OPENAI_REASONING_EFFORT=''

CHATBOT_SAVER_BACKEND="memory"
CHATBOT_STORER_BACKEND="memory"


API_AUTH_ENABLED=False
API_SECRET_KEY=""
API_ACCESS_TOKEN_EXPIRE_SECONDS=36000
API_DOCS_ENABLED=False

API_TELEMETRY_ENABLE=False
API_PHOENIX_COLLECTOR_DOMAIN=http://localhost:6006/
API_PHOENIX_COLLECTOR_PORT=4317
API_PHOENIX_PROJECT_NAME="HITS-Chatbot"
OTEL_PYTHON_EXCLUDED_URLS="liveness"
OTEL_PYTHON_FASTAPI_EXCLUDED_URLS="liveness"

API_DATABASE_BACKEND="sqlite"
API_DATABASE_USERNAME=""
API_DATABASE_PASSWORD=""
API_DATABASE_DOMAIN="localhost"
API_DATABASE_PORT="5432"
API_DATABASE_DBNAME="hits"
API_DATABASE_SSL="disable"
API_SQLITE_PATH="./app.db"

PHOENIX_API_KEY=
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
DEEPSEEK_API_KEY=
OTEL_EXPORTER_OTLP_INSECURE=true
```

### Parameter groups

- **Chatbot and model:** `CHATBOT_MODEL_NAME`, `CHATBOT_PROVIDER_NAME`, and `CHATBOT_MODEL_TEMPERATURE` configure the chatbot and its language model. The `CHATBOT_OPENAI_*` settings apply to the OpenAI Responses API configuration.
- **Conversation state:** `CHATBOT_SAVER_BACKEND` and `CHATBOT_STORER_BACKEND` select the backends used for saving and storing data.
- **API:** `API_*` settings configure authentication, API documentation, telemetry, and database access.
- **Credentials and telemetry export:** `*_API_KEY` settings hold provider credentials; `OTEL_EXPORTER_OTLP_INSECURE` configures the OpenTelemetry exporter.

### Values with special options

Confirm the valid options in the application configuration or code, then fill in the choices for these parameters:

- `CHATBOT_MODEL_NAME`
    - Use the model or deployment name expected by the provider.
    - When using *ollama* as the provider use the names returned by the command `ollama list`.
- `CHATBOT_PROVIDER_NAME`
    - Please, refer to the `model_provider` parameter in the official [langchain reference](https://reference.langchain.com/python/langchain/chat_models/base/init_chat_model), this will get injected inside.
- `CHATBOT_SAVER_BACKEND`
    - `memory`
- `CHATBOT_STORER_BACKEND`
    - `memory`
- `API_DATABASE_BACKEND`
    - `sqlite` -> suggested for local tests and initial developement.
    - `postgres` -> suggested for production environments.
- `API_DATABASE_SSL`
    - `enable`
    - `disable`
- `CHATBOT_USE_RESPONSES_API`, `API_AUTH_ENABLED`, `API_DOCS_ENABLED`, `API_TELEMETRY_ENABLE`, `OTEL_EXPORTER_OTLP_INSECURE` — boolean settings; document the accepted true/false format used by the application.

## UI configuration

```dotenv
UI_API_DOMAIN=
UI_API_PORT=
UI_API_AUTH=
UI_API_OVER_TLS=
```

Set `UI_API_AUTH` on `true` only when `API_AUTH_ENABLED` on the API env file has the same value.

## Other configurations

The other configurations are very straightforward and are not treated in this file.
