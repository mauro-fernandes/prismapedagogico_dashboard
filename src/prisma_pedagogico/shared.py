"""Shared utility functions used by all pages.

Extracted from ``app.py`` to break the circular import that occurs when
page modules (``pages/*.py``) import from ``app`` while ``app`` loads them
via ``st.navigation``.
"""

from __future__ import annotations

from datetime import date
import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

from prisma_pedagogico.core.answer_key_loader import (
    AnswerKeyLoadResult,
    load_answer_keys_by_segment,
)
from prisma_pedagogico.core.analysis import (
    enrich_question_summary_with_answer_key as _enrich_question_summary_with_answer_key,
)
from prisma_pedagogico.core.data_loader import persist_uploaded_files
from prisma_pedagogico.core.student_responses_loader import (
    DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR,
    StudentResponsesLoadResult,
    discover_student_response_files,
    load_student_responses,
)


# ---------------------------------------------------------------------------
# Answer-key helpers
# ---------------------------------------------------------------------------


@st.cache_data
def _load_answer_keys_cached(root: str) -> dict:
    """Cache answer-key loading to avoid repeated disk I/O on every Streamlit rerun."""
    return load_answer_keys_by_segment(root)


def _select_answer_key_for_segment(
    valid_keys: list[AnswerKeyLoadResult],
    seg_selecionado: str,
) -> AnswerKeyLoadResult | None:
    """Return the answer key to use for the selected segment.

    When only one valid key is available, it is returned immediately.
    When multiple valid keys exist, a sidebar selectbox is shown so the
    user can pick the correct quiz version.
    """
    if not valid_keys:
        return None

    if len(valid_keys) == 1:
        return valid_keys[0]

    sorted_keys = sorted(valid_keys, key=lambda k: k.quiz_version or "", reverse=True)
    labels = [k.quiz_version or k.source_filename for k in sorted_keys]

    sidebar_key = f"answer_key_version_{seg_selecionado}"
    if sidebar_key in st.session_state and st.session_state[sidebar_key] not in labels:
        del st.session_state[sidebar_key]

    selected_label = st.sidebar.selectbox(
        "Versão do gabarito",
        labels,
        key=sidebar_key,
        help="Múltiplos gabaritos encontrados para este segmento. Selecione a versão correta.",
    )
    return sorted_keys[labels.index(selected_label)]


# ---------------------------------------------------------------------------
# Upload dialog
# ---------------------------------------------------------------------------


@st.dialog("Enviar arquivos CSV", dismissible=True, width="large")
def render_upload_dialog(upload_dir: Path) -> None:
    """Prompt the user to upload corrected student-response CSV files."""
    st.write(
        "Nenhum arquivo CSV de respostas foi encontrado. Envie um ou mais arquivos já corrigidos para alimentar o painel."
    )
    uploaded_files = st.file_uploader(
        "Selecione os arquivos CSV", type=["csv"], accept_multiple_files=True
    )
    st.caption(f"Os arquivos serão salvos em {upload_dir.as_posix()}.")

    if st.button("Salvar arquivos", type="primary"):
        if not uploaded_files:
            st.warning("Selecione pelo menos um arquivo CSV antes de salvar.")
            return
        saved_files = persist_uploaded_files(uploaded_files, upload_dir)
        st.session_state["upload_notice"] = [f.name for f in saved_files]
        st.rerun()


def should_open_upload_dialog(has_csv_files: bool, upload_button_clicked: bool) -> bool:
    """Return whether the CSV upload dialog should open on this run."""
    return (not has_csv_files) or upload_button_clicked


# ---------------------------------------------------------------------------
# Filter helpers
# ---------------------------------------------------------------------------


def _hash_dataframe_for_cache(df: pd.DataFrame) -> str:
    """Return a stable hash for DataFrame cache keys.

    Uses JSON serialization with a defensive default handler so object columns
    (including list-like tags) can be hashed consistently across reruns.
    """
    payload = df.to_json(
        orient="split",
        date_format="iso",
        index=True,
        default_handler=str,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@st.cache_data(
    hash_funcs={
        pd.DataFrame: _hash_dataframe_for_cache,
    }
)
def enrich_question_summary_cached(
    question_summary: pd.DataFrame,
    answer_key_df: pd.DataFrame,
) -> pd.DataFrame:
    """Cache the enrichment merge to reduce rerun latency on stable inputs."""
    return _enrich_question_summary_with_answer_key(question_summary, answer_key_df)


def _build_filter_options(
    df: pd.DataFrame,
    segmento: str,
    unidade: str = "Todas",
) -> tuple[list[str], list[str]]:
    """Return Unidade and Turma options scoped to the selected segment and unit."""
    filtered_df = df.copy()
    if segmento != "Todos" and "segmento" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["segmento"].astype(str) == segmento]

    unidade_column = "unidade" if "unidade" in filtered_df.columns else "class_name"
    if unidade != "Todas" and unidade_column in filtered_df.columns:
        filtered_df = filtered_df[filtered_df[unidade_column].astype(str) == unidade]

    unidades_disp = ["Todas"]
    if unidade_column in filtered_df.columns:
        unidades_disp.extend(
            sorted(filtered_df[unidade_column].dropna().astype(str).unique())
        )

    turmas_disp = ["Todas"]
    turma_column = "turma" if "turma" in filtered_df.columns else "external_id"
    if turma_column in filtered_df.columns:
        turmas_disp.extend(
            sorted(filtered_df[turma_column].dropna().astype(str).unique())
        )

    return unidades_disp, turmas_disp


def _select_sidebar_value(label: str, options: list[str], key: str) -> str:
    """Select a sidebar value while keeping invalid stale state out of the UI."""
    if key in st.session_state and st.session_state[key] not in options:
        st.session_state[key] = options[0]
    index = options.index(st.session_state.get(key, options[0])) if options else 0
    return st.sidebar.selectbox(label, options, index=index, key=key)


def _build_pdf_filename(
    segmento: str, turma: str, unidade: str, disciplina: str = ""
) -> str:
    """Build an informative PDF filename from the current filters."""
    parts = ["relatorio_diag"]
    if segmento:
        parts.append(f"seg{segmento}")
    if turma:
        parts.append(turma)
    if unidade:
        parts.append(unidade)
    if disciplina:
        parts.append(disciplina)
    parts.append(date.today().strftime("%Y%m%d"))
    return "_".join(parts) + ".pdf"


def make_report_context_key(*parts: str) -> str:
    """Return a deterministic string key for a combination of filter values.

    Used to detect when the user requests a report for the same context that
    was already generated, so the "Gerar" button can be disabled.
    """
    return "|".join(p.strip() for p in parts)


def render_pdf_auto_download_script(button_label: str) -> None:
    """Inject a one-shot JS snippet that auto-clicks a download button by label.

    Uses ``window.parent.document`` so the click reaches the Streamlit host
    frame (same technique as the anchor-navbar component).  The snippet retries
    up to 5 times with 300 ms spacing to handle render delays, then gives up.
    """
    import streamlit.components.v1 as components

    safe_label = button_label.replace("\\", "\\\\").replace("'", "\\'")
    components.html(
        f"""<script>
        (function() {{
            function tryClick(retries) {{
                var btns = window.parent.document.querySelectorAll('button');
                for (var i = 0; i < btns.length; i++) {{
                    if (btns[i].innerText.trim().includes('{safe_label}')) {{
                        btns[i].click();
                        return;
                    }}
                }}
                if (retries > 0) {{
                    setTimeout(function() {{ tryClick(retries - 1); }}, 300);
                }}
            }}
            setTimeout(function() {{ tryClick(5); }}, 400);
        }})();
        </script>""",
        height=0,
    )


# ---------------------------------------------------------------------------
# Data loading (shared by all pages)
# ---------------------------------------------------------------------------


def load_data() -> tuple[StudentResponsesLoadResult, pd.DataFrame]:
    """Load student responses and return (load_result, dataframe).

    Renders only the filter section title. Call render_sidebar_data_source() at the
    end of the sidebar to display source status and upload controls.
    """
    DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    load_result = load_student_responses(
        upload_dir=DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR
    )
    df = load_result.dataframe

    st.sidebar.title("Filtros de Análise")

    if not load_result.validation.is_valid:
        _render_schema_validation_warning(load_result)
        st.stop()

    return load_result, df


def render_sidebar_data_source(load_result: StudentResponsesLoadResult) -> None:
    """Render data source status and upload controls at the end of sidebar.

    Call this function at the very end of the sidebar, after PDF/batch generation controls.
    """
    st.sidebar.divider()

    _render_source_status(load_result)
    _render_upload_notice()

    available_csv_files = discover_student_response_files(
        DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR
    )
    upload_button_clicked = st.sidebar.button(
        "\U0001f4e4 Fazer upload", width="stretch"
    )
    if should_open_upload_dialog(bool(available_csv_files), upload_button_clicked):
        render_upload_dialog(DEFAULT_STUDENT_RESPONSES_UPLOAD_DIR)


def _render_source_status(load_result: StudentResponsesLoadResult) -> None:
    """Render a small source summary in the sidebar."""
    if load_result.uses_mock_data:
        st.sidebar.warning(
            f"{load_result.warning_tag}: nenhum CSV de respostas foi encontrado em data/uploads/student_responses."
        )
        st.warning(f"{load_result.warning_tag}: painel carregado com dados fictícios.")
        return
    st.sidebar.success("CSV de respostas detectados em data/uploads/student_responses")
    st.sidebar.markdown("**Arquivos disponíveis**")
    for source_file in load_result.source_files:
        st.sidebar.write(f"- {source_file.name}")
    st.sidebar.caption(f"Fonte agregada: {load_result.source_label}")


def _render_upload_notice() -> None:
    """Show a one-time success message after files are uploaded."""
    uploaded_files = st.session_state.pop("upload_notice", None)
    if uploaded_files:
        st.success(f"Arquivos enviados com sucesso: {', '.join(uploaded_files)}")


def _render_schema_validation_warning(load_result: StudentResponsesLoadResult) -> None:
    """Show actionable schema errors and stop misleading analytics rendering."""
    validation = load_result.validation
    if validation.is_valid:
        return
    st.error(
        "Os CSVs enviados nao seguem o schema esperado em data/anchors/student_responses_schema.json."
    )
    if validation.missing_required_columns:
        colunas = ", ".join(validation.missing_required_columns)
        st.warning(f"Colunas obrigatorias ausentes: {colunas}")
    st.info(
        "Ajuste os arquivos em data/uploads/student_responses ou use o dialogo de upload para reenviar CSVs validos."
    )
