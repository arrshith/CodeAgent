# CodeAgent

CodeAgent is an AI-powered engineering assistant that converts a natural-language product idea into a structured plan and generated code files.

It includes:
- A CLI runner for scripted and terminal workflows.
- A Streamlit UI for interactive project generation.
- A LangGraph multi-stage workflow (`planner -> architect -> coder`) with filesystem-safe tools.

## Architecture

Core workflow lives in [`agent/graph.py`](/home/arrshith.reddy/CodeAgent/agent/graph.py):
1. `planner_agent`: creates a structured `Plan`.
2. `architect_agent`: expands the plan into ordered implementation tasks.
3. `coder_agent`: executes tasks with guarded read/write tools.

Data contracts are defined in [`agent/states.py`](/home/arrshith.reddy/CodeAgent/agent/states.py), and file operations are restricted to a configured project root in [`agent/tools.py`](/home/arrshith.reddy/CodeAgent/agent/tools.py).

## Production-Readiness Improvements Included

- Centralized runtime config in [`agent/config.py`](/home/arrshith.reddy/CodeAgent/agent/config.py).
- Environment-driven model provider and model selection.
- Strict path validation to prevent writes outside the project root.
- Atomic file writes for better crash safety.
- Input validation and stronger error handling in CLI and UI paths.
- Debug/verbose flags disabled by default and controlled via env vars.
- Modernized `pyproject.toml` with build config, scripts, and optional dev tooling.
- Automated unit tests for critical path and filesystem safety behavior.

## Prerequisites

- Python `3.11+`
- An API key for at least one model provider:
  - Google GenAI (`GOOGLE_API_KEY`) when `CODEAGENT_MODEL_PROVIDER=google`
  - Groq (`GROQ_API_KEY`) when `CODEAGENT_MODEL_PROVIDER=groq`

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .
cp .env.example .env
```

For development tools:

```bash
python -m pip install -e .[dev]
```

## Environment Variables

See [`.env.example`](/home/arrshith.reddy/CodeAgent/.env.example) and set values in `.env`.

Recommended values:

```dotenv
# Provider: google | groq
CODEAGENT_MODEL_PROVIDER=google

# Optional: overrides default model for selected provider
CODEAGENT_MODEL=gemini-2.5-flash

# Directory where generated files are written
CODEAGENT_PROJECT_ROOT=generated_project

# Logging and runtime behavior
CODEAGENT_LOG_LEVEL=INFO
CODEAGENT_DEBUG=false
CODEAGENT_VERBOSE=false
CODEAGENT_LLM_TEMPERATURE=0

# Provider key(s)
GOOGLE_API_KEY=
GROQ_API_KEY=
```

## Usage

### CLI

Run with inline prompt:

```bash
codeagent "Build a FastAPI todo service with tests and Docker support"
```

Run with prompt file:

```bash
codeagent --prompt-file prompt.txt --recursion-limit 30 --json
```

You can also run directly:

```bash
python main.py "Build a Flask app with auth and SQLite"
```

### Streamlit UI

```bash
streamlit run ui.py
```

The UI supports:
- Prompt entry and generation execution.
- File browser for generated outputs.
- ZIP download of the generated project.

## Repository Layout

- [`main.py`](/home/arrshith.reddy/CodeAgent/main.py): CLI entrypoint.
- [`ui.py`](/home/arrshith.reddy/CodeAgent/ui.py): Streamlit interface.
- [`agent/config.py`](/home/arrshith.reddy/CodeAgent/agent/config.py): environment configuration.
- [`agent/graph.py`](/home/arrshith.reddy/CodeAgent/agent/graph.py): LangGraph orchestration.
- [`agent/prompts.py`](/home/arrshith.reddy/CodeAgent/agent/prompts.py): prompt templates.
- [`agent/states.py`](/home/arrshith.reddy/CodeAgent/agent/states.py): Pydantic schemas.
- [`agent/tools.py`](/home/arrshith.reddy/CodeAgent/agent/tools.py): guarded filesystem tools.
- [`tests/test_states.py`](/home/arrshith.reddy/CodeAgent/tests/test_states.py): schema validation tests.
- [`tests/test_tools.py`](/home/arrshith.reddy/CodeAgent/tests/test_tools.py): filesystem tool tests.
- [`generated_project/`](/home/arrshith.reddy/CodeAgent/generated_project): generated output folder.

## Validation Commands

```bash
source .venv/bin/activate
python -m py_compile agent/__init__.py main.py ui.py agent/config.py agent/graph.py agent/prompts.py agent/states.py agent/tools.py tests/test_states.py tests/test_tools.py
python -m unittest discover -s tests -v
```

## Deployment Notes

- Run with non-root permissions.
- Keep API keys in environment variables or a secret manager.
- Set `CODEAGENT_PROJECT_ROOT` to an isolated writable directory.
- Keep `CODEAGENT_DEBUG=false` and `CODEAGENT_VERBOSE=false` in production.
- Add request-level authentication/rate limiting if exposing this behind an API.

## License

MIT
