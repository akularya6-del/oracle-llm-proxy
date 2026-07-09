from oracle.config import get_settings
from oracle.models.base import BaseLanguageModel
from oracle.models.bedrock import create_bedrock_model


class ModelRegistry:
    """
    Central registry for instantiating model wrappers.
    In V3.0.1 (Bedrock Edition), we map logical roles to Bedrock models.
    """

    def __init__(self):
        self.settings = get_settings()
        self._instances: dict[str, BaseLanguageModel] = {}

    def get_model(self, role_id: str) -> BaseLanguageModel:
        if role_id in self._instances:
            return self._instances[role_id]

        instance = self._create_model(role_id)
        self._instances[role_id] = instance
        return instance

    def _create_model(self, role_id: str) -> BaseLanguageModel:
        keys = self.settings.models

        return create_bedrock_model(
            role=role_id, api_key=keys.BEDROCK_API_KEY, base_url=keys.BEDROCK_PROXY_URL
        )


# Global singleton registry
registry = ModelRegistry()


def get_model(role_id: str) -> BaseLanguageModel:
    """Helper to get a model instance from the global registry."""
    return registry.get_model(role_id)
