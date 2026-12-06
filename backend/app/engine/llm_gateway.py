import time
from dataclasses import dataclass
from typing import Any

import litellm
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.security import decrypt_secret

# Disable telemetry in LiteLLM for strict enterprise privacy
litellm.telemetry = False


@dataclass
class LLMCallResult:
    content: str
    latency_ms: int
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    raw_response: dict[str, Any]


class UnifiedModelGateway:
    """
    Provider-agnostic LLM gateway supporting OpenAI, Anthropic, Gemini,
    Azure OpenAI, AWS Bedrock, Ollama, vLLM, and OpenAI-compatible endpoints.
    """

    @staticmethod
    def _build_model_string(provider: str, model_name: str) -> str:
        prefix_map = {
            "openai": "",
            "anthropic": "anthropic/",
            "gemini": "gemini/",
            "azure": "azure/",
            "bedrock": "bedrock/",
            "ollama": "ollama/",
            "vllm": "hosted_vllm/",
            "openai_compatible": "openai/",
        }
        prefix = prefix_map.get(provider.lower(), "")
        return model_name if model_name.startswith(prefix) else f"{prefix}{model_name}"

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(
            (litellm.RateLimitError, litellm.ServiceUnavailableError, litellm.Timeout)
        ),
        reraise=True,
    )
    async def generate(
        self,
        provider: str,
        model_name: str,
        messages: list[dict[str, str]],
        api_key_encrypted: str | None = None,
        api_base: str | None = None,
        parameters: dict[str, Any] | None = None,
        response_format: dict[str, Any] | None = None,
    ) -> LLMCallResult:
        full_model = self._build_model_string(provider, model_name)
        api_key = decrypt_secret(api_key_encrypted) if api_key_encrypted else None
        params = parameters or {}

        start = time.perf_counter()
        response = await litellm.acompletion(
            model=full_model,
            messages=messages,
            api_key=api_key,
            api_base=api_base,
            temperature=params.get("temperature", 0.0),
            max_tokens=params.get("max_tokens", 1024),
            timeout=params.get("timeout", 30),
            response_format=response_format,
        )
        latency_ms = int((time.perf_counter() - start) * 1000)

        usage = response.usage
        prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
        completion_tokens = getattr(usage, "completion_tokens", 0) or 0
        total_tokens = getattr(usage, "total_tokens", prompt_tokens + completion_tokens)

        try:
            cost_usd = float(litellm.completion_cost(completion_response=response))
        except Exception:
            cost_usd = 0.0

        content = response.choices[0].message.content or ""
        return LLMCallResult(
            content=content,
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost_usd=round(cost_usd, 6),
            raw_response=response.model_dump(),
        )
