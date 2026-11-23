from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI

from tinytrot_shop_assistant.config import Settings

# TODO 1: define the token scope constant for Azure OpenAI
COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"


def build_client(settings: Settings) -> OpenAI:
    token_provider = get_bearer_token_provider(DefaultAzureCredential(), COGNITIVE_SCOPE)

    # TODO 2: build base_url from settings.endpoint + "openai/v1/"
    #         (careful: what if the endpoint in .env has no trailing slash?)
    base_url = f"{settings.endpoint.rstrip('/')}/openai/v1/"

    return OpenAI(base_url=base_url, api_key=token_provider)
