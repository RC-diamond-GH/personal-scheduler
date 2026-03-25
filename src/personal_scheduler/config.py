from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class ConfigError(ValueError):
    """Raised when config content is invalid."""


@dataclass(frozen=True)
class LLMSettings:
    provider: str
    model: str
    timeout_seconds: int
    base_url: str
    api_key: str


def _parse_scalar(raw: str) -> Any:
    value = raw.strip()
    if value == "":
        return ""
    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        return value[1:-1]
    lower = value.lower()
    if lower in {"true", "false"}:
        return lower == "true"
    if value.isdigit():
        return int(value)
    return value


def parse_simple_yaml(content: str) -> dict[str, Any]:
    """
    Parse a tiny YAML subset (mapping only, 2-space indentation).
    This is intentionally minimal for the generated config template.
    """
    root: dict[str, Any] = {}
    # stack items: (indent_level_spaces, current_mapping)
    stack: list[tuple[int, dict[str, Any]]] = [(-2, root)]

    for line in content.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if indent % 2 != 0:
            raise ConfigError("YAML 缩进必须是 2 的倍数。")

        stripped = line.strip()
        if ":" not in stripped:
            raise ConfigError(f"无效配置行: {line}")
        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()

        while stack and indent <= stack[-1][0]:
            stack.pop()
        if not stack:
            raise ConfigError("配置缩进结构错误。")
        target = stack[-1][1]

        if raw_value == "":
            child: dict[str, Any] = {}
            target[key] = child
            stack.append((indent, child))
        else:
            target[key] = _parse_scalar(raw_value)

    return root


def load_llm_settings(config_text: str) -> LLMSettings:
    data = parse_simple_yaml(config_text)
    llm = data.get("llm")
    if not isinstance(llm, dict):
        raise ConfigError("缺少 llm 配置块。")

    provider = str(llm.get("provider", "")).strip().lower()
    model = str(llm.get("model", "")).strip()
    timeout = llm.get("timeout_seconds", 60)
    if not isinstance(timeout, int) or timeout <= 0:
        raise ConfigError("llm.timeout_seconds 必须是正整数。")
    if provider not in {"openai", "gemini"}:
        raise ConfigError("llm.provider 仅支持 openai 或 gemini。")
    if not model:
        raise ConfigError("llm.model 不能为空。")

    provider_block = llm.get(provider)
    if not isinstance(provider_block, dict):
        raise ConfigError(f"缺少 llm.{provider} 配置块。")

    base_url = str(provider_block.get("base_url", "")).strip()
    api_key = str(provider_block.get("api_key", "")).strip()
    if not base_url:
        raise ConfigError(f"llm.{provider}.base_url 不能为空。")
    if not api_key:
        raise ConfigError(f"llm.{provider}.api_key 不能为空。")

    return LLMSettings(
        provider=provider,
        model=model,
        timeout_seconds=timeout,
        base_url=base_url,
        api_key=api_key,
    )

