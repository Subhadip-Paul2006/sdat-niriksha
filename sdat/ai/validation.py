"""Safe connection testing and availability verification for AI providers.

AGENTS.md §11 Invariants:
1. Provider connection tests must NEVER transmit target-project source code or file snippets.
2. Only minimal non-confidential ping prompts are used.
3. Errors are handled gracefully and returned as descriptive diagnostic messages.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Tuple

from sdat.ai.config import AIConfig

logger = logging.getLogger("sdat.ai.validation")

TEST_PROMPT = "Health check: respond with 'OK'."


def validate_provider_connection(config: AIConfig) -> Tuple[bool, str]:
    """Test connection and credentials for the given AIConfig without sending source code.

    Returns:
        (success, message): A boolean indicating connection status and a human-readable message.
    """
    if not config.enabled or config.provider in ("none", "deterministic", ""):
        return True, "Deterministic mode active — no external network access required."

    provider = config.provider.lower()

    # 1. Local Ollama Runtime
    if provider == "ollama":
        base_url = (config.base_url or "http://localhost:11434").rstrip("/")
        try:
            req = urllib.request.Request(f"{base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=min(5.0, config.timeout_seconds)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                models = [m.get("name", "") for m in data.get("models", [])]
                model_name = config.model or "qwen2.5-coder"
                matching = [m for m in models if model_name in m]
                if matching:
                    return True, f"Ollama is reachable at {base_url}. Model '{matching[0]}' is installed."
                return True, (
                    f"Ollama is reachable at {base_url}. Model '{model_name}' was not found in tags: "
                    f"{', '.join(models[:5]) or 'none'}. (May need 'ollama pull {model_name}')"
                )
        except urllib.error.URLError as exc:
            return False, f"Could not connect to Ollama at {base_url}: {exc.reason}. Is the Ollama service running?"
        except Exception as exc:
            return False, f"Ollama connection check failed: {exc}"

    # 2. Remote Providers require an API key
    if not config.api_key:
        return False, f"API key is missing for remote provider '{provider}'."

    # 3. Google GenAI / Gemini
    if provider in ("gemini", "gemma", "google_genai", "google-genai"):
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=config.api_key)
            test_config = types.GenerateContentConfig(
                max_output_tokens=10,
                temperature=0.0,
            )
            model_id = config.model or "gemini-2.5-flash"
            resp = client.models.generate_content(
                model=model_id,
                contents=TEST_PROMPT,
                config=test_config,
            )
            txt = (resp.text or "").strip()
            return True, f"Successfully connected to Google GenAI ({model_id}): response '{txt[:30]}'."
        except ImportError:
            return False, "Package 'google-genai' is not installed in the current environment."
        except Exception as exc:
            return False, f"Google GenAI connection failed: {exc}"

    # 4. OpenRouter
    if provider == "openrouter":
        try:
            base_url = (config.base_url or "https://openrouter.ai/api/v1").rstrip("/")
            url = f"{base_url}/chat/completions"
            payload = {
                "model": config.model or "qwen/qwen3-coder:free",
                "messages": [{"role": "user", "content": TEST_PROMPT}],
                "max_tokens": 10,
                "temperature": 0.0,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {config.api_key}",
                    "HTTP-Referer": "https://github.com/Subhadip-Paul2006/DEV-Week3",
                    "X-Title": "SDAT-Audit-Tool",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=min(10.0, config.timeout_seconds)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                choices = data.get("choices", [])
                if choices:
                    return True, f"Successfully connected to OpenRouter ({config.model or 'qwen/qwen3-coder:free'})."
                return True, "Connected to OpenRouter (response received)."
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8")
            except Exception:
                pass
            return False, f"OpenRouter API returned HTTP {exc.code}: {exc.reason} {err_body[:100]}"
        except Exception as exc:
            return False, f"OpenRouter connection check failed: {exc}"

    # 5. Anthropic
    if provider == "anthropic":
        try:
            base_url = (config.base_url or "https://api.anthropic.com/v1").rstrip("/")
            url = f"{base_url}/messages"
            payload = {
                "model": config.model or "claude-3-5-sonnet-latest",
                "max_tokens": 10,
                "messages": [{"role": "user", "content": TEST_PROMPT}],
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": config.api_key,
                    "anthropic-version": "2023-06-01",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=min(10.0, config.timeout_seconds)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("content"):
                    return True, f"Successfully connected to Anthropic ({config.model})."
                return True, "Connected to Anthropic (response received)."
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8")
            except Exception:
                pass
            return False, f"Anthropic API returned HTTP {exc.code}: {exc.reason} {err_body[:100]}"
        except Exception as exc:
            return False, f"Anthropic connection check failed: {exc}"

    # 6. OpenAI / OpenAI-compatible
    if provider in ("openai", "openai-compatible", "groq", "mistral", "cohere"):
        try:
            default_base = (
                "https://api.groq.com/openai/v1"
                if provider == "groq"
                else "https://api.mistral.ai/v1"
                if provider == "mistral"
                else "https://api.openai.com/v1"
            )
            base_url = (config.base_url or default_base).rstrip("/")
            url = f"{base_url}/chat/completions"
            payload = {
                "model": config.model or "gpt-4o-mini",
                "messages": [{"role": "user", "content": TEST_PROMPT}],
                "max_tokens": 10,
            }
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {config.api_key}",
                },
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=min(10.0, config.timeout_seconds)) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("choices"):
                    return True, f"Successfully connected to {provider} ({config.model})."
                return True, f"Connected to {provider} (response received)."
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8")
            except Exception:
                pass
            return False, f"{provider.capitalize()} API returned HTTP {exc.code}: {exc.reason} {err_body[:100]}"
        except Exception as exc:
            return False, f"{provider.capitalize()} connection check failed: {exc}"

    return False, f"Unsupported or unconfigured provider: '{provider}'."
