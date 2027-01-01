from __future__ import annotations

import json
import os
import urllib.request
import urllib.error
from dataclasses import dataclass


@dataclass
class AgentResult:
    provider: str
    model: str
    role: str
    status: str
    answer: str = ""
    error: str = ""


class ProviderError(RuntimeError):
    pass


class OpenAICompatible:
    def __init__(self, name, key, url, model_env, default):
        self.name = name
        self.key = key
        self.url = url.rstrip("/")
        self.model = os.getenv(model_env, default)

    def configured(self):
        return bool(os.getenv(self.key))

    def complete(self, prompt, system, timeout=45):
        key = os.getenv(self.key)
        if not key:
            raise ProviderError("API key is not configured")
        data = json.dumps({
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }).encode()
        request = urllib.request.Request(
            self.url + "/chat/completions",
            data=data,
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        )
        return _json(request, timeout)["choices"][0]["message"]["content"]


class Anthropic:
    name = "anthropic"

    def __init__(self):
        self.model = os.getenv("F5R_ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")

    def configured(self):
        return bool(os.getenv("ANTHROPIC_API_KEY"))

    def complete(self, prompt, system, timeout=45):
        key = os.getenv("ANTHROPIC_API_KEY")
        if not key:
            raise ProviderError("API key is not configured")
        data = json.dumps({
            "model": self.model, "max_tokens": 1800, "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }).encode()
        request = urllib.request.Request(
            "https://api.anthropic.com/v1/messages", data=data,
            headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        )
        return _json(request, timeout)["content"][0]["text"]


class Gemini:
    name = "gemini"

    def __init__(self):
        self.model = os.getenv("F5R_GEMINI_MODEL", "gemini-2.0-flash")

    def configured(self):
        return bool(os.getenv("GEMINI_API_KEY"))

    def complete(self, prompt, system, timeout=45):
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise ProviderError("API key is not configured")
        url = "https://generativelanguage.googleapis.com/v1beta/models/" + self.model + ":generateContent"
        data = json.dumps({
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"parts": [{"text": prompt}]}],
        }).encode()
        request = urllib.request.Request(
            url, data=data, headers={"content-type": "application/json", "x-goog-api-key": key},
        )
        return _json(request, timeout)["candidates"][0]["content"]["parts"][0]["text"]


class LocalOllama:
    """Optional local-only Ollama backend; never routes localhost through the proxy."""

    name = "ollama"

    def __init__(self):
        self.base_url = os.getenv("F5R_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
        self.model = os.getenv("F5R_OLLAMA_MODEL", "")

    def _open_local(self, request, timeout):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return opener.open(request, timeout=timeout)

    def _tags(self, timeout=1.2):
        try:
            request = urllib.request.Request(self.base_url + "/api/tags")
            with self._open_local(request, timeout) as response:
                payload = json.loads(response.read(1_000_000).decode("utf-8"))
            models = payload.get("models", []) if isinstance(payload, dict) else []
            names = [item.get("name") for item in models if isinstance(item, dict) and item.get("name")]
            return names
        except (OSError, ValueError, urllib.error.URLError, TimeoutError):
            return []

    def configured(self):
        models = self._tags()
        if not models:
            return False
        if self.model and self.model in models:
            return True
        if self.model:
            return False
        self.model = models[0]
        return True

    def complete(self, prompt, system, timeout=90):
        if not self.configured():
            raise ProviderError("Ollama is not running or no matching local model is installed")
        data = json.dumps({
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "options": {"temperature": 0.2},
        }).encode()
        request = urllib.request.Request(
            self.base_url + "/api/chat", data=data,
            headers={"Content-Type": "application/json"},
        )
        try:
            with self._open_local(request, timeout) as response:
                payload = json.loads(response.read(4_000_000).decode("utf-8"))
            return payload["message"]["content"]
        except (OSError, ValueError, KeyError, urllib.error.URLError, TimeoutError) as exc:
            raise ProviderError("Local Ollama request failed: " + str(exc)[:300]) from exc


def _json(request, timeout):
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read(4_000_000).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise ProviderError("Provider HTTP %s: %s" % (
            exc.code, exc.read(1200).decode("utf-8", "replace")
        )) from exc
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, IndexError) as exc:
        raise ProviderError(str(exc)) from exc


def registry():
    return {
        "openai": OpenAICompatible("openai", "OPENAI_API_KEY",
                                   os.getenv("F5R_OPENAI_BASE_URL", "https://api.openai.com/v1"),
                                   "F5R_OPENAI_MODEL", "gpt-4o-mini"),
        "deepseek": OpenAICompatible("deepseek", "DEEPSEEK_API_KEY",
                                     "https://api.deepseek.com/v1", "F5R_DEEPSEEK_MODEL", "deepseek-chat"),
        "openrouter": OpenAICompatible("openrouter", "OPENROUTER_API_KEY",
                                       "https://openrouter.ai/api/v1", "F5R_OPENROUTER_MODEL",
                                       "openai/gpt-4o-mini"),
        "anthropic": Anthropic(),
        "gemini": Gemini(),
        "ollama": LocalOllama(),
    }


def public_status():
    return ([{"id": "mock", "configured": True, "model": "simulation", "local": True}]
            + [{"id": key, "configured": provider.configured(), "model": provider.model,
                "local": key == "ollama"} for key, provider in registry().items()])
