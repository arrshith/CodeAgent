from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

from agent.config import SETTINGS


def _configure_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, SETTINGS.log_level),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run CodeAgent from the command line")
    parser.add_argument(
        "prompt",
        nargs="?",
        help="Project prompt. If omitted, prompt is read from stdin.",
    )
    parser.add_argument(
        "--prompt-file",
        type=Path,
        help="Path to a text file containing the project prompt.",
    )
    parser.add_argument(
        "--recursion-limit",
        "-r",
        type=int,
        default=20,
        help="Recursion limit for graph execution (default: 20).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print the final result as JSON.",
    )
    return parser.parse_args()


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, dict):
        return {k: _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(v) for v in value]
    return value


def _resolve_prompt(args: argparse.Namespace) -> str:
    if args.prompt and args.prompt_file:
        raise ValueError("Provide either a positional prompt or --prompt-file, not both.")

    if args.prompt_file:
        if not args.prompt_file.exists():
            raise FileNotFoundError(f"Prompt file not found: {args.prompt_file}")
        prompt = args.prompt_file.read_text(encoding="utf-8")
    elif args.prompt:
        prompt = args.prompt
    else:
        prompt = input("Enter your project prompt: ")

    prompt = prompt.strip()
    if not prompt:
        raise ValueError("Project prompt cannot be empty.")
    return prompt


def main() -> int:
    _configure_logging()
    args = _parse_args()

    if args.recursion_limit < 1:
        raise ValueError("--recursion-limit must be >= 1")

    try:
        user_prompt = _resolve_prompt(args)

        # Lazy import avoids model client initialization for --help and similar flows.
        from agent.graph import agent

        result = agent.invoke(
            {"user_prompt": user_prompt},
            {"recursion_limit": args.recursion_limit},
        )

        payload = _to_jsonable(result)
        if args.json:
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            print("CodeAgent run completed successfully.")
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        return 130
    except Exception as exc:
        logging.exception("CodeAgent execution failed")
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
