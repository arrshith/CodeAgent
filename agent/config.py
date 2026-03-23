from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    project_root: Path
    model_provider: str
    model_name: str
    llm_temperature: float
    debug: bool
    verbose: bool
    log_level: str


def load_settings() -> Settings:
    model_provider = os.getenv("CODEAGENT_MODEL_PROVIDER", "google").strip().lower()
    if model_provider not in {"google", "groq"}:
        raise ValueError(
            "CODEAGENT_MODEL_PROVIDER must be either 'google' or 'groq'."
        )

    default_model = (
        "gemini-2.5-flash"
        if model_provider == "google"
        else "meta-llama/llama-4-scout-17b-16e-instruct"
    )
    model_name = os.getenv("CODEAGENT_MODEL", default_model).strip()

    project_root = Path(os.getenv("CODEAGENT_PROJECT_ROOT", "generated_project"))
    project_root = project_root.expanduser()
    if not project_root.is_absolute():
        project_root = (Path.cwd() / project_root).resolve()

    log_level = os.getenv("CODEAGENT_LOG_LEVEL", "INFO").strip().upper()
    if log_level not in {"CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"}:
        raise ValueError(
            "CODEAGENT_LOG_LEVEL must be one of: CRITICAL, ERROR, WARNING, INFO, DEBUG."
        )

    return Settings(
        project_root=project_root,
        model_provider=model_provider,
        model_name=model_name,
        llm_temperature=float(os.getenv("CODEAGENT_LLM_TEMPERATURE", "0")),
        debug=_env_bool("CODEAGENT_DEBUG", default=False),
        verbose=_env_bool("CODEAGENT_VERBOSE", default=False),
        log_level=log_level,
    )


SETTINGS = load_settings()
