"""Batch PDF generation page — generates ZIP with one PDF per turma."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from prisma_pedagogico.core.analysis import (
    filter_questions_by_discipline,
    filter_student_responses,
)
from prisma_pedagogico.core.answer_key_loader import DEFAULT_ANSWER_KEYS_ROOT
from prisma_pedagogico.reports.builder import generate_batch_turmas_zip
from prisma_pedagogico.shared import (
    _build_filter_options,
    _load_answer_keys_cached,
    _select_answer_key_for_segment,
    _select_sidebar_value,
    load_data,
    make_report_context_key,
    render_pdf_auto_download_script,
    render_sidebar_data_source,
)


def _build_zip_filename(segmento: str, unidade: str) -> str:
    parts = ["relatorio_lote"]
    if segmento:
        parts.append(f"seg{segmento}")
    if unidade:
        parts.append(unidade)
    parts.append(date.today().strftime("%Y%m%d"))
    return "_".join(parts) + ".zip"


@st.fragment(run_every=timedelta(seconds=2))
def _batch_status_fragment() -> None:
    """Poll for background batch generation."""
    if "batch_future" in st.session_state:
        future = st.session_state["batch_future"]
        if future.done():
            try:
                st.session_state["batch_zip"] = future.result()
                st.session_state["batch_auto_download"] = True
            except Exception as exc:
                st.error(f"Erro ao gerar lote: {exc}")
            del st.session_state["batch_future"]
        else:
            st.info("\u23f3 Gerando relatórios em lote...")

    if "batch_zip" in st.session_state:
        auto_dl = st.session_state.pop("batch_auto_download", False)
        clicked = st.download_button(
            label="\u2b07\ufe0f Baixar novamente",
            data=st.session_state["batch_zip"],
            file_name=st.session_state.get("batch_filename", "relatorio_lote.zip"),
            mime="application/zip",
            width="stretch",
        )
        if clicked:
            st.session_state["batch_downloaded_ctx"] = st.session_state.get(
                "batch_context_key", ""
            )
            st.rerun(scope="app")
        if auto_dl:
            render_pdf_auto_download_script("Baixar novamente")


def render_batch_page() -> None:
    """Render the batch generation page."""
    load_result, df = load_data()

    # -- Filters: segmento -> unidade --
    segmentos_disp = ["Todos"]
    if "segmento" in df.columns:
        segmentos_disp.extend(sorted(df["segmento"].dropna().astype(str).unique()))
    seg_selecionado = _select_sidebar_value(
        "Selecione o Segmento", segmentos_disp, key="batch_segmento_filter"
    )

    unidades_disp, _ = _build_filter_options(df, seg_selecionado)
    unidade_selecionada = _select_sidebar_value(
        "Selecione a Unidade", unidades_disp, key="batch_unidade_filter"
    )

    df_filtrado = filter_student_responses(
        df,
        segmento=seg_selecionado,
        unidade=unidade_selecionada,
    )

    # Load answer key
    selected_key_df = pd.DataFrame()
    disciplina_selecionada = "Todas"
    if seg_selecionado != "Todos":
        answer_keys_by_seg = _load_answer_keys_cached(str(DEFAULT_ANSWER_KEYS_ROOT))
        seg_keys = answer_keys_by_seg.get(seg_selecionado, [])
        valid_keys = [k for k in seg_keys if k.validation.is_valid]
        selected_key = _select_answer_key_for_segment(valid_keys, seg_selecionado)
        if selected_key is not None:
            selected_key_df = selected_key.dataframe

            disc_options = ["Todas"]
            if "disciplina" in selected_key_df.columns:
                discs = sorted(
                    selected_key_df["disciplina"]
                    .dropna()
                    .loc[lambda s: s != ""]
                    .unique()
                )
                disc_options.extend(discs)
            if len(disc_options) > 1:
                disciplina_selecionada = _select_sidebar_value(
                    "Disciplina", disc_options, key="batch_disciplina_filter"
                )
            df_filtrado = filter_questions_by_discipline(
                df_filtrado, selected_key_df, disciplina_selecionada
            )

    # Identify turmas
    turma_col = "turma" if "turma" in df_filtrado.columns else "external_id"
    turmas = (
        sorted(df_filtrado[turma_col].dropna().unique())
        if turma_col in df_filtrado.columns
        else []
    )

    # -- Main content --
    st.title("\U0001f4e6 Gera\u00e7\u00e3o de Relat\u00f3rios em Lote")
    st.markdown(
        "Gere um arquivo ZIP contendo um relat\u00f3rio PDF para cada turma "
        "do segmento e unidade selecionados."
    )

    if not turmas:
        st.warning("Nenhuma turma encontrada para os filtros selecionados.")
        return

    st.info(
        f"\U0001f4cb **{len(turmas)} turma(s)** ser\u00e3o inclu\u00eddas no lote: "
        f"{', '.join(str(t) for t in turmas)}"
    )

    # -- Generate button --
    current_ctx = make_report_context_key(
        seg_selecionado if seg_selecionado != "Todos" else "",
        unidade_selecionada if unidade_selecionada != "Todas" else "",
        disciplina_selecionada if disciplina_selecionada != "Todas" else "",
    )
    already_downloaded = st.session_state.get("batch_downloaded_ctx") == current_ctx
    generating = "batch_future" in st.session_state

    st.sidebar.divider()
    if st.sidebar.button(
        "\U0001f4e6 Gerar Lote ZIP",
        width="stretch",
        disabled=already_downloaded or generating,
        help=(
            "Lote já gerado para estes filtros. Altere o segmento ou unidade para gerar outro."
            if already_downloaded
            else None
        ),
    ):
        st.session_state.pop("batch_zip", None)
        st.session_state["batch_context_key"] = current_ctx
        st.session_state["batch_filename"] = _build_zip_filename(
            seg_selecionado if seg_selecionado != "Todos" else "",
            unidade_selecionada if unidade_selecionada != "Todas" else "",
        )
        if "pdf_executor" not in st.session_state:
            st.session_state["pdf_executor"] = ThreadPoolExecutor(max_workers=1)

        st.session_state["batch_future"] = st.session_state["pdf_executor"].submit(
            generate_batch_turmas_zip,
            df=df_filtrado,
            answer_key_df=selected_key_df,
            segmento=seg_selecionado if seg_selecionado != "Todos" else "",
            unidade=unidade_selecionada if unidade_selecionada != "Todas" else "",
            disciplina=(
                disciplina_selecionada if disciplina_selecionada != "Todas" else ""
            ),
        )

    with st.sidebar:
        _batch_status_fragment()
    st.sidebar.divider()

    # Render data source and upload at end of sidebar
    render_sidebar_data_source(load_result)


render_batch_page()
