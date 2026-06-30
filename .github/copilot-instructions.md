# Project Guidelines: Prisma Pedagógico (CED 01 - EJA)

## Business Context

- This project analyzes educational diagnostic data for "Educação de Jovens e Adultos" (EJA) at CED 01.
- **Domain Language:** Keep domain language and UI labels in Portuguese (pt-BR) to match the existing educational context (e.g., `Media_Portugues`, `Media_Matematica`, `Turma`, `Habilidade`, `Gargalo`).
- **Core Requirement:** The application MUST always be able to accept, process, and present data from BOTH segments simultaneously ("2º Segmento" and "3º Segmento").

## Architecture & Modularization (Current Refactoring Phase)

- **Current State:** The application currently has a monolithic `app.py`.
- **Immediate Goal:** Refactor `app.py` into a strict modular architecture.
- **Structure:**
  - `src/prisma_pedagogico/app.py`: Main entry point for the UI (Streamlit layout only).
  - `src/prisma_pedagogico/cli.py`: Thin CLI wrapper defined in `pyproject.toml`.
  - `src/prisma_pedagogico/core/`: Data ingestion, processing, and ETL logic (e.g., `data_loader.py`).
  - `src/prisma_pedagogico/components/`: UI components and Plotly charts (e.g., `charts.py`, `metrics.py`).
- **Anchor Files:** Reference data structures and CSV schemas are located in `data/anchors/`. Always read the context from these files to predict column names correctly.

## Performance & Memory Management (Strict Rules)

- **PDF Generation (FPDF2):** NEVER save PDFs to the local disk. ALWAYS return the bytes in memory: `bytes(pdf.output())`.
- **Charts (Plotly):** To inject Plotly charts into FPDF2, use `fig.to_image(format="png")` wrapped in an `io.BytesIO()` object to force strict in-memory handling and prevent temporary disk writes.
- **Streamlit UI:** Avoid excessive `st.session_state` usage. Rely on `@st.cache_data` and hash functions like `_hash_dataframe_for_cache` to stabilize widgets.

## Context Boundaries for AI Assistants

- **NEVER** request, read, or process the full content of raw CSV data files in the chat prompts.
- To understand data structures, rely strictly on `df.dtypes.to_dict()`, `df.columns`, or the schema JSONs in `data/anchors/`.

## Development Workflow

- **Comments-First Development (Recommended):** Write docstrings defining the function's contract and business logic _before_ writing the implementation.
- Prefer explicit type hints for public functions (e.g., `-> pd.DataFrame`).
- Use `@st.cache_data` for data-loading and transformation steps to optimize Streamlit.

## Build and Test

- Stack: Python 3.10+, Streamlit, Pandas, Plotly.
- Install: `pip install -e .`
- Run: `prisma-pedagogico` or `streamlit run src/prisma_pedagogico/app.py`
- **Unit Testing:** All core data transformations and metric calculations must have tests (using `pytest`). Test the logic in `core/` before it reaches the UI.

## Pitfalls to Avoid

- Streamlit reruns the script on every interaction; avoid mutable global state.
- Keep CLI behavior stable: `sys.argv` is intentionally rewritten before calling Streamlit.
- Do not invent column names; rely on the mock data structure currently in `app.py` or the Anchor Files.
