from __future__ import annotations

import io
import json
from pathlib import Path
import zipfile

import streamlit as st

from agent.config import SETTINGS
from agent.tools import init_project_root

PROJECT_ROOT = Path(init_project_root())


# ----------- Helpers ------------
def list_project_files(root: Path) -> list[Path]:
    if not root.exists():
        return []
    return sorted(path for path in root.rglob("*") if path.is_file())


def read_file_preview(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "Binary file preview is not supported."


def to_jsonable(value):
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_jsonable(v) for v in value]
    return value


def build_zip_bytes(root: Path) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for file_path in list_project_files(root):
            rel_path = file_path.relative_to(root).as_posix()
            archive.writestr(rel_path, file_path.read_bytes())
    buffer.seek(0)
    return buffer.getvalue()


# ----------- UI Layout ------------
st.set_page_config(page_title="CodeAgent", layout="wide")
st.title("CodeAgent - AI Project Code Generator")
st.caption(
    f"Provider: {SETTINGS.model_provider} | Model: {SETTINGS.model_name} | Output: {PROJECT_ROOT}"
)

if "selected_file" not in st.session_state:
    st.session_state.selected_file = None

# ----------- Sidebar (File Browser) ----------
st.sidebar.subheader("Generated Project Files")
all_files = list_project_files(PROJECT_ROOT)

if all_files:
    for file_path in all_files:
        rel = file_path.relative_to(PROJECT_ROOT).as_posix()
        if st.sidebar.button(rel, key=f"file-{rel}", use_container_width=True):
            st.session_state.selected_file = rel
else:
    st.sidebar.info("No files generated yet.")

if all_files:
    zip_bytes = build_zip_bytes(PROJECT_ROOT)
    st.sidebar.download_button(
        label="Download Project as ZIP",
        data=zip_bytes,
        file_name="generated_project.zip",
        mime="application/zip",
        use_container_width=True,
    )

# ----------- Main Panel ------------
prompt = st.text_area("Describe the project you want to generate:", height=180)
recursion_limit = st.number_input(
    "Recursion limit",
    min_value=1,
    max_value=200,
    value=20,
    step=1,
)

if st.button("Generate Project", type="primary"):
    if not prompt.strip():
        st.warning("Please enter a project prompt before generating.")
    else:
        with st.spinner("Running CodeAgent..."):
            try:
                # Lazy import avoids early model-client initialization before generation starts.
                from agent.graph import agent

                result = agent.invoke(
                    {"user_prompt": prompt.strip()},
                    {"recursion_limit": int(recursion_limit)},
                )
                st.session_state.last_result = to_jsonable(result)
                st.success("Project generated successfully.")
            except Exception as exc:
                st.error(f"Generation failed: {exc}")

if "last_result" in st.session_state:
    st.subheader("Latest Result")
    st.code(json.dumps(st.session_state.last_result, indent=2), language="json")

selected_file = st.session_state.selected_file
if selected_file:
    selected_path = PROJECT_ROOT / selected_file
    if selected_path.exists() and selected_path.is_file():
        st.subheader(f"File Preview: {selected_file}")
        st.code(read_file_preview(selected_path), language=selected_path.suffix.lstrip("."))
    else:
        st.warning("Selected file no longer exists. Generate again or reselect a file.")
