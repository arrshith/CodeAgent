from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class File(BaseModel):
    path: str = Field(
        min_length=1,
        description="The path to the file to be created or modified.",
    )
    purpose: str = Field(
        min_length=1,
        description="The purpose of the file, e.g. main application logic.",
    )

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        normalized = value.strip().replace("\\", "/")
        if not normalized:
            raise ValueError("File path cannot be empty.")
        if normalized.startswith("/") or normalized.startswith("../") or "/../" in normalized:
            raise ValueError("File path must stay within the project root.")
        return normalized


class Plan(BaseModel):
    name: str = Field(min_length=1, description="The name of the app to be built.")
    description: str = Field(
        min_length=1,
        description="A one-line description of the application to build.",
    )
    techstack: str = Field(
        min_length=1,
        description="The technology stack to use for the app.",
    )
    features: list[str] = Field(
        default_factory=list,
        description="A list of features the app should include.",
    )
    files: list[File] = Field(
        default_factory=list,
        description="A list of files to create, each with a path and purpose.",
    )


class ImplementationTask(BaseModel):
    filepath: str = Field(
        min_length=1,
        description="The path to the file to be modified.",
    )
    task_description: str = Field(
        min_length=1,
        description="A detailed description of the implementation task.",
    )

    @field_validator("filepath")
    @classmethod
    def validate_filepath(cls, value: str) -> str:
        normalized = value.strip().replace("\\", "/")
        if not normalized:
            raise ValueError("Task filepath cannot be empty.")
        if normalized.startswith("/") or normalized.startswith("../") or "/../" in normalized:
            raise ValueError("Task filepath must stay within the project root.")
        return normalized


class TaskPlan(BaseModel):
    implementation_steps: list[ImplementationTask] = Field(
        default_factory=list,
        description="Ordered list of implementation tasks.",
    )

    # Ignore extra keys in LLM output to avoid hard failures on minor schema drift.
    model_config = ConfigDict(extra="ignore")


class CoderState(BaseModel):
    task_plan: TaskPlan = Field(description="Plan for tasks to implement.")
    current_step_idx: int = Field(default=0, ge=0, description="Current task index.")
    current_file_content: Optional[str] = Field(
        default=None,
        description="Content of the file currently being edited.",
    )
