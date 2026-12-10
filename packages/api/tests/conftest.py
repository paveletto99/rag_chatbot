import os

# The API creates its settings and engine on import. Use isolated settings for collection.
os.environ.update(
    {
        "API_AUTH_ENABLED": "false",
        "API_SECRET_KEY": "pytest-only",
        "API_ACCESS_TOKEN_EXPIRE_SECONDS": "60",
        "API_DOCS_ENABLED": "false",
        "API_TELEMETRY_ENABLE": "false",
        "API_PHOENIX_COLLECTOR_DOMAIN": "localhost",
        "API_PHOENIX_COLLECTOR_PORT": "4317",
        "API_PHOENIX_PROJECT_NAME": "pytest",
        "API_DATABASE_BACKEND": "sqlite",
        "API_DATABASE_USERNAME": "",
        "API_DATABASE_PASSWORD": "",
        "API_DATABASE_DOMAIN": "",
        "API_DATABASE_PORT": "",
        "API_DATABASE_DBNAME": "",
        "API_DATABASE_SSL": "",
        "API_SQLITE_PATH": ":memory:",
        "CHATBOT_CONFIG_FILE": "",
        "CHATBOT_MODEL_NAME": "pytest",
        "CHATBOT_PROVIDER_NAME": "pytest",
        "CHATBOT_MODEL_TEMPERATURE": "0",
        "CHATBOT_USE_RESPONSES_API": "false",
        "CHATBOT_SAVER_BACKEND": "memory",
        "CHATBOT_STORER_BACKEND": "memory",
    }
)
