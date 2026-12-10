import pytest
from chatbot_orchestrator import ChatbotSettings
from chatbot_orchestrator.gateway_agent_config import (
    AzureGatewayAgentSettings,
    GatewayHarnessSettings,
)


def test_chatbot_toml_keeps_environment_overrides(tmp_path, monkeypatch):
    settings_path = tmp_path / "chatbot.toml"
    settings_path.write_text(
        '[chatbot]\ngraph_name = "BasicRagGraph"\nmodel_name = "fixture"\n'
        'provider_name = "offline"\nmodel_temperature = 0.1\n'
        'saver_backend = "memory"\nstorer_backend = "memory"\nuniversity = "fixture"\n',
        encoding="utf-8",
    )
    for key in ChatbotSettings.model_fields:
        monkeypatch.delenv(f"CHATBOT_{key}", raising=False)
    monkeypatch.setenv("CHATBOT_CONFIG_FILE", str(settings_path))
    monkeypatch.setenv("CHATBOT_MODEL_NAME", "override")

    settings = ChatbotSettings()

    assert settings.GRAPH_NAME == "BasicRagGraph"
    assert settings.MODEL_NAME == "override"
    assert settings.MODEL_TEMPERATURE == 0.1


def test_worker_rejects_changed_tool_fixture(tmp_path):
    settings_path = tmp_path / "gateway.toml"
    settings_path.write_text('[harness]\nmodel = "offline"\n', encoding="utf-8")

    with pytest.raises(ValueError, match="Gateway TOML changed since startup"):
        GatewayHarnessSettings.from_toml(settings_path, "sha256:" + "0" * 64)


@pytest.mark.parametrize("model", ["auto", "my-router"])
def test_worker_loads_azure_deployment(tmp_path, model):
    settings_path = tmp_path / "gateway.azure.toml"
    settings_path.write_text(
        f'[harness]\nprovider = "azure"\nmodel = "{model}"\n'
        'base_url = "https://fixture.services.ai.azure.com/openai/v1"\n',
        encoding="utf-8",
    )

    settings = GatewayHarnessSettings.from_toml(settings_path)
    assert isinstance(settings.harness, AzureGatewayAgentSettings)
    assert settings.harness.model == model
    assert settings.harness.base_url == "https://fixture.services.ai.azure.com/openai/v1/"


@pytest.mark.parametrize(
    "endpoint",
    [
        "http://fixture.openai.azure.com/openai/v1/",
        "https://fixture.openai.azure.com.example.com/openai/v1/",
        "https://fixture.openai.azure.com@other.example.com/openai/v1/",
    ],
)
def test_worker_rejects_untrusted_azure_endpoints(tmp_path, endpoint):
    settings_path = tmp_path / "gateway.azure.toml"
    settings_path.write_text(
        '[harness]\nprovider = "azure"\nmodel = "auto"\n'
        f'base_url = "{endpoint}"\n',
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Azure base URL"):
        GatewayHarnessSettings.from_toml(settings_path)
