from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.globals import set_debug, set_verbose
from langgraph.graph import END, START, StateGraph

from .config import SETTINGS
from .prompts import architect_prompt, coder_system_prompt, planner_prompt
from .states import CoderState, Plan, TaskPlan
from .tools import get_current_directory, list_files, read_file, write_file

logger = logging.getLogger(__name__)

load_dotenv()
set_debug(SETTINGS.debug)
set_verbose(SETTINGS.verbose)

coder_tools = [read_file, write_file, list_files, get_current_directory]


@lru_cache(maxsize=1)
def get_llm() -> Any:
    if SETTINGS.model_provider == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=SETTINGS.model_name,
            temperature=SETTINGS.llm_temperature,
        )

    from langchain_groq import ChatGroq

    return ChatGroq(
        model=SETTINGS.model_name,
        temperature=SETTINGS.llm_temperature,
    )


@lru_cache(maxsize=1)
def get_react_agent() -> Any:
    return create_agent(model=get_llm(), tools=coder_tools)


# 1) PLANNER AGENT -> produces Plan

def planner_agent(state: dict[str, Any]) -> dict[str, Any]:
    user_prompt = str(state.get("user_prompt", "")).strip()
    if not user_prompt:
        raise ValueError("user_prompt must not be empty.")

    response = get_llm().with_structured_output(Plan).invoke(planner_prompt(user_prompt))
    if response is None:
        raise ValueError("Planner did not return a valid response.")
    return {"plan": response}


# 2) ARCHITECT AGENT -> produces TaskPlan

def architect_agent(state: dict[str, Any]) -> dict[str, Any]:
    plan: Plan = state["plan"]
    response = get_llm().with_structured_output(TaskPlan).invoke(
        architect_prompt(plan=plan.model_dump_json())
    )
    if response is None:
        raise ValueError("Architect did not return a valid response.")
    return {"task_plan": response}


# 3) CODER AGENT -> uses tools to create files

def coder_agent(state: dict[str, Any]) -> dict[str, Any]:
    coder_state: CoderState | None = state.get("coder_state")
    if coder_state is None:
        coder_state = CoderState(task_plan=state["task_plan"], current_step_idx=0)

    steps = coder_state.task_plan.implementation_steps
    if coder_state.current_step_idx >= len(steps):
        return {"coder_state": coder_state, "status": "DONE"}

    current_task = steps[coder_state.current_step_idx]
    existing_content = read_file.run(current_task.filepath)

    user_prompt = (
        f"Task: {current_task.task_description}\n"
        f"File: {current_task.filepath}\n"
        f"Existing content:\n{existing_content}\n"
        "Use write_file(path, content) to save your changes."
    )

    try:
        get_react_agent().invoke(
            {
                "messages": [
                    {"role": "system", "content": coder_system_prompt()},
                    {"role": "user", "content": user_prompt},
                ]
            }
        )
    except Exception as exc:
        logger.exception(
            "Coder step failed at index %s for file %s",
            coder_state.current_step_idx,
            current_task.filepath,
        )
        raise RuntimeError(
            f"Failed while applying task for '{current_task.filepath}'"
        ) from exc

    coder_state.current_step_idx += 1
    status = "DONE" if coder_state.current_step_idx >= len(steps) else "IN_PROGRESS"
    return {"coder_state": coder_state, "status": status}


# 4) GRAPH WORKFLOW

graph = StateGraph(dict)

graph.add_node("planner", planner_agent)
graph.add_node("architect", architect_agent)
graph.add_node("coder", coder_agent)

graph.add_edge(START, "planner")
graph.add_edge("planner", "architect")
graph.add_edge("architect", "coder")
graph.add_conditional_edges(
    "coder",
    lambda s: "END" if s.get("status") == "DONE" else "coder",
    {"END": END, "coder": "coder"},
)

agent = graph.compile()
