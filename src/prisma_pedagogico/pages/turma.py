"""Turma dashboard page — migrated from app.py."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pandas as pd
import streamlit as st
from prisma_pedagogico.components.navbar import render_anchor_navbar
from prisma_pedagogico.core.analysis import (
    build_class_performance_summary,
    build_descriptor_performance_summary,
    build_discipline_comparison_by_turma,
    build_discrimination_index,
    build_gargalo_summary,
    build_performance_band_distribution,
    build_question_accuracy_summary,
    build_response_dashboard_metrics,
    build_student_ranking,
    build_turma_performance_summary,
    filter_questions_by_discipline,
    filter_student_responses,
)
from prisma_pedagogico.core.answer_key_loader import DEFAULT_ANSWER_KEYS_ROOT
from prisma_pedagogico.components.charts import (
    render_descriptor_performance_bar,
    render_discipline_comparison_by_turma,
    render_gargalo_bar,
    render_performance_bands_bar,
    render_student_ranking_table,
    render_turma_performance_bar,
    render_turma_performance_box,
    render_unidade_performance_bar,
    render_question_accuracy_bar,
)
from prisma_pedagogico.components.metrics import render_response_metric_cards
from prisma_pedagogico.reports.builder import generate_turma_report
from prisma_pedagogico.shared import (
    _build_filter_options,
    _build_pdf_filename,
    _load_answer_keys_cached,
    _select_answer_key_for_segment,
    _select_sidebar_value,
    enrich_question_summary_cached,
    load_data,
    make_report_context_key,
    render_pdf_auto_download_script,
    render_sidebar_data_source,
)


# ---------------------------------------------------------------------------
# PDF report — async generation
# ---------------------------------------------------------------------------


def _render_pdf_sidebar(
    *,
    df_filtrado: pd.DataFrame,
    metricas: dict,
    resumo_turmas: pd.DataFrame,
    resumo_questoes: pd.DataFrame,
    gargalo_summary: pd.DataFrame,
    faixas_desempenho: pd.DataFrame,
    comparativo_disciplinas: pd.DataFrame,
    resumo_descritores: pd.DataFrame,
    ranking: pd.DataFrame,
    discrimination_index: pd.DataFrame,
    segmento: str,
    turma: str,
    unidade: str,
    disciplina: str = "",
) -> None:
    """Render PDF generation button + async download in the sidebar."""
    current_ctx = make_report_context_key(segmento, turma, unidade, disciplina)
    already_downloaded = st.session_state.get("pdf_downloaded_ctx") == current_ctx
    generating = "pdf_future" in st.session_state

    st.sidebar.divider()

    if st.sidebar.button(
        "\U0001f4c4 Gerar Relatório PDF",
        width="stretch",
        disabled=already_downloaded or generating,
        help=(
            "Relatório já gerado para este contexto. Altere os filtros para gerar outro."
            if already_downloaded
            else None
        ),
    ):
        st.session_state.pop("pdf_report", None)
        st.session_state["pdf_context_key"] = current_ctx
        st.session_state["pdf_filename"] = _build_pdf_filename(
            segmento, turma, unidade, disciplina
        )
        if "pdf_executor" not in st.session_state:
            st.session_state["pdf_executor"] = ThreadPoolExecutor(max_workers=1)

        st.session_state["pdf_future"] = st.session_state["pdf_executor"].submit(
            generate_turma_report,
            df_filtrado=df_filtrado,
            metricas=metricas,
            resumo_turmas=resumo_turmas,
            resumo_questoes=resumo_questoes,
            gargalo_summary=gargalo_summary,
            faixas_desempenho=faixas_desempenho,
            comparativo_disciplinas=comparativo_disciplinas,
            resumo_descritores=resumo_descritores,
            ranking=ranking,
            discrimination_index=discrimination_index,
            segmento=segmento,
            turma=turma,
            unidade=unidade,
            disciplina=disciplina,
        )

    with st.sidebar:
        _pdf_status_fragment()

    st.sidebar.divider()


@st.fragment(run_every=timedelta(seconds=2))
def _pdf_status_fragment() -> None:
    """Poll for background PDF generation and show download button when ready."""
    if "pdf_future" in st.session_state:
        future = st.session_state["pdf_future"]
        if future.done():
            try:
                st.session_state["pdf_report"] = future.result()
                st.session_state["pdf_auto_download"] = True
            except Exception as exc:
                st.error(f"Erro ao gerar PDF: {exc}")
            del st.session_state["pdf_future"]
        else:
            st.info("\u23f3 Gerando relatório PDF em segundo plano...")

    if "pdf_report" in st.session_state:
        auto_dl = st.session_state.pop("pdf_auto_download", False)
        clicked = st.download_button(
            label="\u2b07\ufe0f Baixar novamente",
            data=st.session_state["pdf_report"],
            file_name=st.session_state.get("pdf_filename", "relatorio_diag.pdf"),
            mime="application/pdf",
            width="stretch",
        )
        if clicked:
            st.session_state["pdf_downloaded_ctx"] = st.session_state.get(
                "pdf_context_key", ""
            )
            st.rerun(scope="app")
        if auto_dl:
            render_pdf_auto_download_script("Baixar novamente")


# ---------------------------------------------------------------------------
# Main page render
# ---------------------------------------------------------------------------


def render_turma_page() -> None:
    """Render the turma dashboard page."""
    load_result, df = load_data()

    segmentos_disp = ["Todos"]
    if "segmento" in df.columns:
        segmentos_disp.extend(sorted(df["segmento"].dropna().astype(str).unique()))
    seg_selecionado = _select_sidebar_value(
        "Selecione o Segmento", segmentos_disp, key="segmento_filter"
    )

    unidades_disp, turmas_disp = _build_filter_options(df, seg_selecionado)
    unidade_selecionada = _select_sidebar_value(
        "Selecione a Unidade", unidades_disp, key="unidade_filter"
    )

    _, turmas_disp = _build_filter_options(df, seg_selecionado, unidade_selecionada)
    turma_selecionada = _select_sidebar_value(
        "Selecione a Turma", turmas_disp, key="turma_filter"
    )

    df_filtrado = filter_student_responses(
        df,
        segmento=seg_selecionado,
        unidade=unidade_selecionada,
        turma=turma_selecionada,
    )

    # Load answer key and discipline filter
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
                    "Disciplina", disc_options, key="disciplina_filter"
                )
            df_filtrado = filter_questions_by_discipline(
                df_filtrado, selected_key_df, disciplina_selecionada
            )

    metricas = build_response_dashboard_metrics(df_filtrado)
    resumo_questoes = build_question_accuracy_summary(df_filtrado)
    resumo_unidades = build_class_performance_summary(df_filtrado)
    resumo_turmas = build_turma_performance_summary(df_filtrado)
    faixas_desempenho = build_performance_band_distribution(df_filtrado)

    resumo_descritores = pd.DataFrame()
    comparativo_disciplinas = pd.DataFrame()
    if not selected_key_df.empty and not resumo_questoes.empty:
        resumo_questoes = enrich_question_summary_cached(
            resumo_questoes, selected_key_df
        )
        resumo_descritores = build_descriptor_performance_summary(resumo_questoes)
        if disciplina_selecionada == "Todas":
            comparativo_disciplinas = build_discipline_comparison_by_turma(
                df_filtrado, selected_key_df
            )
    gargalo_summary = build_gargalo_summary(resumo_questoes)

    ranking = build_student_ranking(df_filtrado)
    disc_index = build_discrimination_index(df_filtrado)

    _render_pdf_sidebar(
        df_filtrado=df_filtrado,
        metricas=metricas,
        resumo_turmas=resumo_turmas,
        resumo_questoes=resumo_questoes,
        gargalo_summary=gargalo_summary,
        faixas_desempenho=faixas_desempenho,
        comparativo_disciplinas=comparativo_disciplinas,
        resumo_descritores=resumo_descritores,
        ranking=ranking,
        discrimination_index=disc_index,
        segmento=seg_selecionado if seg_selecionado != "Todos" else "",
        turma=turma_selecionada if turma_selecionada != "Todas" else "",
        unidade=unidade_selecionada if unidade_selecionada != "Todas" else "",
        disciplina=disciplina_selecionada if disciplina_selecionada != "Todas" else "",
    )

    render_anchor_navbar()
    st.markdown('<div class="main-content">', unsafe_allow_html=True)
    st.title("📊 Painel de Inteligência Pedagógica - CED 01")
    st.markdown("Análise dos acertos por questão em avaliações já corrigidas.")

    render_response_metric_cards(metricas)
    seg_label = load_result.detected_segment or "não identificado"
    st.caption(
        f"Fonte agregada: {load_result.source_label} | Segmento detectado: {seg_label}"
    )

    st.divider()
    col_graf1, col_graf2 = st.columns(2)
    with col_graf1:
        render_unidade_performance_bar(resumo_unidades)
    with col_graf2:
        render_turma_performance_box(df_filtrado)

    st.divider()
    render_turma_performance_bar(resumo_turmas)
    st.divider()
    render_performance_bands_bar(faixas_desempenho)
    st.divider()
    render_discipline_comparison_by_turma(comparativo_disciplinas)
    st.divider()
    render_question_accuracy_bar(resumo_questoes)
    st.divider()
    render_gargalo_bar(gargalo_summary)
    st.divider()
    render_student_ranking_table(ranking)
    st.divider()
    render_descriptor_performance_bar(resumo_descritores)
    st.markdown("</div>", unsafe_allow_html=True)

    # Render data source and upload at end of sidebar
    render_sidebar_data_source(load_result)


render_turma_page()
