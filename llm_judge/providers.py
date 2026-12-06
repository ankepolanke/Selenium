"""Dostawcy LLM-as-a-Judge: Anthropic, OpenAI, Google Gemini.

Wszyscy dostają ten sam prompt, zrzut ekranu i schemat JSON; format wymusza structured outputs danego API,
a judge.py waliduje odpowiedź lokalnie pełnym schematem.
"""
from __future__ import annotations

import base64
import copy
import json
import os
from dataclasses import dataclass, field
from typing import Any

DEFAULT_MODELS = {
    "anthropic": "claude-opus-5-5",
    "openai": "gpt-6.2-astra",
    "gemini": "gemini-3.8-flash",
}
PROVIDER_ORDER = ("anthropic", "openai", "gemini")
CREDENTIAL_ENV = {
    "anthropic": ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"),
    "openai": ("OPENAI_API_KEY",),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
}
MAX_OUTPUT_TOKENS = 16000

# minimum, maximum, minItems itd. nie są obsługiwane przez wszystkie API; sprawdza je lokalna walidacja w judge.py.
_SCHEMA_KEYS_FOR_API = {"type", "properties", "required", "items", "enum", "description",
                        "additionalProperties", "title"}


class JudgeProviderError(RuntimeError):
    """Błąd przejściowy (odmowa, ucięta odpowiedź, przeciążenie, sieć): judge.py ponawia próbę."""


class JudgeConfigurationError(RuntimeError):
    """Poświadczenia, środki na koncie, model albo żądanie odrzucone przez API: ponawianie nic nie da."""


CREDENTIAL_HINTS = {
    "anthropic": "ustaw ANTHROPIC_API_KEY w pliku .env (klucz z https://platform.claude.com/settings/keys) "
                 "albo zaloguj się poleceniem `ant auth login`",
    "openai": "ustaw OPENAI_API_KEY w pliku .env",
    "gemini": "ustaw GEMINI_API_KEY (albo GOOGLE_API_KEY) w pliku .env",
}

# Anthropic zwraca brak środków na koncie jako HTTP 400. 408, 409, 429 i 5xx są przejściowe.
_FATAL_HTTP_STATUSES = {400, 401, 402, 403, 404, 413, 422}


def _api_error(provider: str, status: int | None, error: Exception) -> RuntimeError:
    message = f"{provider}: HTTP {status}: {error}"
    if status in _FATAL_HTTP_STATUSES:
        if status in (401, 403):
            message += f" (sprawdź poświadczenia: {CREDENTIAL_HINTS[provider]})"
        return JudgeConfigurationError(message)
    return JudgeProviderError(message)


@dataclass
class JudgeResponse:
    raw_text: str
    parsed: Any
    metadata: dict = field(default_factory=dict)


def schema_for_api(schema: dict, integer_enums: bool = True) -> dict:
    """Upraszcza schemat do podzbioru akceptowanego przez structured outputs wszystkich trzech API.

    ``integer_enums=False`` usuwa listy ``enum`` z pól liczbowych (dla API przyjmujących wyłącznie
    wyliczenia tekstowe); zakres wartości i tak sprawdza lokalna walidacja pełnym schematem.
    """
    def strip(node: Any) -> Any:
        if isinstance(node, dict):
            result = {}
            for key, value in node.items():
                if key not in _SCHEMA_KEYS_FOR_API:
                    continue
                if key == "enum" and not integer_enums and node.get("type") == "integer":
                    continue
                if key == "properties":
                    result[key] = {name: strip(child) for name, child in value.items()}
                else:
                    result[key] = strip(value)
            return result
        if isinstance(node, list):
            return [strip(item) for item in node]
        return node

    return strip(copy.deepcopy(schema))


class JudgeProvider:
    name = "base"

    def __init__(self, model: str | None = None) -> None:
        self.model = resolve_model(self.name, model)

    def evaluate(self, system_prompt: str, user_text: str, image_png: bytes, schema: dict) -> JudgeResponse:
        raise NotImplementedError


class AnthropicProvider(JudgeProvider):
    """Claude przez SDK ``anthropic`` (ANTHROPIC_API_KEY albo ``ant auth login``).

    Model nie przyjmuje temperature/top_p, głębokość myślenia steruje ``effort``. Przy ``fallbacks: "default"``
    API ponawia żądanie odrzucone przez politykę na modelu zastępczym i odnotowuje to w metadanych.
    """
    name = "anthropic"

    def __init__(self, model: str | None = None, effort: str = "high") -> None:
        super().__init__(model)
        import anthropic

        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        # SDK zgłasza brak poświadczeń dopiero przy pierwszym żądaniu, jako TypeError.
        if not (self.client.api_key or self.client.auth_token or self.client.credentials):
            raise JudgeConfigurationError(f"Brak poświadczeń Anthropic: {CREDENTIAL_HINTS[self.name]}.")
        self.effort = effort

    def evaluate(self, system_prompt: str, user_text: str, image_png: bytes, schema: dict) -> JudgeResponse:
        image_data = base64.standard_b64encode(image_png).decode("ascii")
        try:
            with self.client.beta.messages.stream(
                model=self.model,
                max_tokens=MAX_OUTPUT_TOKENS,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                thinking={"type": "adaptive"},
                output_config={
                    "effort": self.effort,
                    "format": {"type": "json_schema", "schema": schema_for_api(schema)},
                },
                system=system_prompt,
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image_data}},
                        {"type": "text", "text": user_text},
                    ],
                }],
            ) as stream:
                message = stream.get_final_message()
        except self._anthropic.APIStatusError as error:
            raise _api_error(self.name, error.status_code, error) from error
        except self._anthropic.APIConnectionError as error:
            raise JudgeProviderError(f"{self.name}: błąd połączenia z API: {error}") from error

        if message.stop_reason == "refusal":
            details = getattr(message, "stop_details", None)
            raise JudgeProviderError(f"Model odmówił odpowiedzi (stop_reason=refusal): {details}")
        if message.stop_reason == "max_tokens":
            raise JudgeProviderError("Odpowiedź ucięta (stop_reason=max_tokens).")
        text = "".join(block.text for block in message.content if block.type == "text")
        if not text.strip():
            raise JudgeProviderError("Model nie zwrócił treści tekstowej.")
        fallback_switches = [
            {"from": block.from_.model, "to": block.to.model}
            for block in message.content if block.type == "fallback"
        ]
        usage = message.usage
        return JudgeResponse(
            raw_text=text,
            parsed=json.loads(text),
            metadata={
                "provider": self.name,
                "requested_model": self.model,
                "served_model": message.model,
                "fallback_switches": fallback_switches,
                "stop_reason": message.stop_reason,
                "effort": self.effort,
                "request_id": getattr(message, "_request_id", None),
                "input_tokens": getattr(usage, "input_tokens", None),
                "output_tokens": getattr(usage, "output_tokens", None),
            },
        )


class OpenAIProvider(JudgeProvider):
    """Modele OpenAI przez Responses API (SDK ``openai``); klucz w zmiennej OPENAI_API_KEY."""
    name = "openai"

    def __init__(self, model: str | None = None) -> None:
        super().__init__(model)
        import openai

        self._openai = openai
        self.client = openai.OpenAI()

    def evaluate(self, system_prompt: str, user_text: str, image_png: bytes, schema: dict) -> JudgeResponse:
        image_url = "data:image/png;base64," + base64.standard_b64encode(image_png).decode("ascii")
        try:
            response = self.client.responses.create(
                model=self.model,
                instructions=system_prompt,
                input=[{
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": user_text},
                        {"type": "input_image", "image_url": image_url, "detail": "high"},
                    ],
                }],
                text={"format": {"type": "json_schema", "name": "ux_verdict", "schema": schema_for_api(schema),
                                 "strict": True}},
                max_output_tokens=MAX_OUTPUT_TOKENS,
            )
        except self._openai.APIStatusError as error:
            raise _api_error(self.name, error.status_code, error) from error
        except self._openai.APIConnectionError as error:
            raise JudgeProviderError(f"{self.name}: błąd połączenia z API: {error}") from error
        if response.status == "incomplete":
            raise JudgeProviderError(f"Odpowiedź niekompletna: {response.incomplete_details}")
        for item in response.output:
            for content in getattr(item, "content", None) or []:
                if getattr(content, "type", "") == "refusal":
                    raise JudgeProviderError(f"Model odmówił odpowiedzi: {content.refusal}")
        text = response.output_text
        if not text.strip():
            raise JudgeProviderError("Model nie zwrócił treści tekstowej.")
        usage = response.usage
        return JudgeResponse(
            raw_text=text,
            parsed=json.loads(text),
            metadata={
                "provider": self.name,
                "requested_model": self.model,
                "served_model": response.model,
                "status": response.status,
                "response_id": response.id,
                "input_tokens": getattr(usage, "input_tokens", None),
                "output_tokens": getattr(usage, "output_tokens", None),
            },
        )


class GeminiProvider(JudgeProvider):
    """Modele Google Gemini przez SDK ``google-genai``; klucz w zmiennej GEMINI_API_KEY (lub GOOGLE_API_KEY)."""
    name = "gemini"

    def __init__(self, model: str | None = None) -> None:
        super().__init__(model)
        from google import genai
        from google.genai import errors, types

        self.types = types
        self._errors = errors
        self.client = genai.Client()

    def evaluate(self, system_prompt: str, user_text: str, image_png: bytes, schema: dict) -> JudgeResponse:
        types = self.types
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=[types.Part.from_bytes(data=image_png, mime_type="image/png"), user_text],
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_json_schema=schema_for_api(schema, integer_enums=False),
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                ),
            )
        except self._errors.APIError as error:
            raise _api_error(self.name, error.code, error) from error
        text = response.text or ""
        if not text.strip():
            finish = response.candidates[0].finish_reason if response.candidates else "brak kandydatów"
            raise JudgeProviderError(f"Model nie zwrócił treści (finish_reason={finish}).")
        usage = response.usage_metadata
        return JudgeResponse(
            raw_text=text,
            parsed=json.loads(text),
            metadata={
                "provider": self.name,
                "requested_model": self.model,
                "served_model": getattr(response, "model_version", None) or self.model,
                "finish_reason": str(response.candidates[0].finish_reason) if response.candidates else None,
                "input_tokens": getattr(usage, "prompt_token_count", None),
                "output_tokens": getattr(usage, "candidates_token_count", None),
            },
        )


PROVIDERS = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
}


def resolve_model(name: str, model: str | None = None) -> str:
    return model or os.environ.get(f"LLM_MODEL_{name.upper()}", "").strip() or DEFAULT_MODELS[name]


def has_credentials(name: str) -> bool:
    return any(os.environ.get(variable, "").strip() for variable in CREDENTIAL_ENV[name])


def provider_chain(primary: str | None = None, primary_model: str | None = None,
                   fallback: bool = True) -> list[tuple[str, str]]:
    """Dostawca główny (--provider / LLM_PROVIDER), a za nim pozostali, którzy mają klucz w środowisku.

    LLM_MODEL dotyczy tylko dostawcy głównego; zapasowi biorą LLM_MODEL_<DOSTAWCA> albo model domyślny.
    """
    first = (primary or os.environ.get("LLM_PROVIDER") or "anthropic").strip().lower()
    if first not in PROVIDERS:
        raise ValueError(f"Nieznany dostawca '{first}'. Dostępni: {', '.join(PROVIDERS)}.")
    chain = [(first, resolve_model(first, primary_model or os.environ.get("LLM_MODEL", "").strip() or None))]
    if fallback:
        chain += [(name, resolve_model(name)) for name in PROVIDER_ORDER if name != first and has_credentials(name)]
    return chain


def create_provider(name: str, model: str | None = None) -> JudgeProvider:
    if name not in PROVIDERS:
        raise ValueError(f"Nieznany dostawca '{name}'. Dostępni: {', '.join(PROVIDERS)}.")
    try:
        return PROVIDERS[name](model)
    except JudgeConfigurationError:
        raise
    except ImportError as error:
        raise JudgeConfigurationError(
            f"Brak pakietu SDK dostawcy '{name}' ({error}). Uruchom: poetry install") from error
    except Exception as error:  # OpenAI i Gemini zgłaszają brak klucza już w konstruktorze klienta
        raise JudgeConfigurationError(
            f"Nie udało się utworzyć klienta '{name}': {str(error).rstrip('.')}. "
            f"Konfiguracja: {CREDENTIAL_HINTS[name]}.") from error
