"""Individual student report page."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from prisma_pedagogico.core.analysis import (
    build_question_accuracy_summary,
    build_student_performance_profile,
    filter_questions_by_discipline,
    filter_student_responses,
)
from prisma_pedagogico.core.answer_key_loader import DEFAULT_ANSWER_KEYS_ROOT
from prisma_pedagogico.reports.builder import generate_student_report
from prisma_pedagogico.shared import (
    _build_filter_options,
    _load_answer_keys_cached,
    _select_answer_key_for_segment,
    _select_sidebar_value,
    enrich_question_summary_cached,
    load_data,
    make_report_context_key,
    render_pdf_auto_download_script,
    render_sidebar_data_source,
)


def _build_student_pdf_filename(student_name: str, turma: str, segmento: str) -> str:
    parts = ["relatorio_aluno"]
    if segmento:
        parts.append(f"seg{segmento}")
    if turma:
        parts.append(turma)
    # Sanitize student name for filename
    safe_name = (
        "".join(c if c.isalnum() or c in (" ", "-", "_") else "_" for c in student_name)
        .strip()
        .replace(" ", "_")
    )
    parts.append(safe_name)
    parts.append(date.today().strftime("%Y%m%d"))
    return "_".join(parts) + ".pdf"


@st.fragment(run_every=timedelta(seconds=2))
def _student_pdf_status_fragment() -> None:
    """Poll for background student PDF generation."""
    if "student_pdf_future" in st.session_state:
        future = st.session_state["student_pdf_future"]
        if future.done():
            try:
                st.session_state["student_pdf_report"] = future.result()
                st.session_state["student_pdf_auto_download"] = True
            except Exception as exc:
                st.error(f"Erro ao gerar PDF: {exc}")
            del st.session_state["student_pdf_future"]
        else:
            st.info("\u23f3 Gerando relatório do aluno em segundo plano...")

    if "student_pdf_report" in st.session_state:
        auto_dl = st.session_state.pop("student_pdf_auto_download", False)
        clicked = st.download_button(
            label="\u2b07\ufe0f Baixar novamente",
            data=st.session_state["student_pdf_report"],
            file_name=st.session_state.get(
                "student_pdf_filename", "relatorio_aluno.pdf"
            ),
            mime="application/pdf",
            width="stretch",
        )
        if clicked:
            st.session_state["student_pdf_downloaded_ctx"] = st.session_state.get(
                "student_pdf_context_key", ""
            )
            st.rerun(scope="app")
        if auto_dl:
            render_pdf_auto_download_script("Baixar novamente")


def render_aluno_page() -> None:
    """Render the individual student report page."""
    load_result, df = load_data()

    # -- Filters: segmento -> unidade -> turma -> aluno --
    segmentos_disp = ["Todos"]
    if "segmento" in df.columns:
        segmentos_disp.extend(sorted(df["segmento"].dropna().astype(str).unique()))
    seg_selecionado = _select_sidebar_value(
        "Selecione o Segmento", segmentos_disp, key="aluno_segmento_filter"
    )

    unidades_disp, _ = _build_filter_options(df, seg_selecionado)
    unidade_selecionada = _select_sidebar_value(
        "Selecione a Unidade", unidades_disp, key="aluno_unidade_filter"
    )

    _, turmas_disp = _build_filter_options(df, seg_selecionado, unidade_selecionada)
    turma_selecionada = _select_sidebar_value(
        "Selecione a Turma", turmas_disp, key="aluno_turma_filter"
    )

    if turma_selecionada == "Todas":
        st.title("👤 Relatório Individual de Aluno")
        st.info("Selecione uma turma específica na sidebar para ver os alunos.")
        return

    df_turma = filter_student_responses(
        df,
        segmento=seg_selecionado,
        unidade=unidade_selecionada,
        turma=turma_selecionada,
    )

    if df_turma.empty or "student_name" not in df_turma.columns:
        st.warning("Nenhum dado de aluno dispon\u00edvel para a turma selecionada.")
        return

    # Load answer key for enrichment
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
                    "Disciplina", disc_options, key="aluno_disciplina_filter"
                )
            df_turma = filter_questions_by_discipline(
                df_turma, selected_key_df, disciplina_selecionada
            )

    # Student dropdown
    alunos = sorted(df_turma["student_name"].dropna().unique())
    aluno_selecionado = _select_sidebar_value(
        "Selecione o Aluno", alunos, key="aluno_student_filter"
    )

    # Build profile
    profile = build_student_performance_profile(df_turma, aluno_selecionado)
    if not profile:
        st.warning(f"Aluno '{aluno_selecionado}' n\u00e3o encontrado nos dados.")
        return

    # Enriched question summary for descriptor info
    enriched_q_summary = pd.DataFrame()
    if not selected_key_df.empty:
        q_summary = build_question_accuracy_summary(df_turma)
        if not q_summary.empty:
            enriched_q_summary = enrich_question_summary_cached(
                q_summary, selected_key_df
            )

    # -- PDF sidebar --
    current_ctx = make_report_context_key(
        seg_selecionado,
        turma_selecionada if turma_selecionada != "Todas" else "",
        aluno_selecionado,
        disciplina_selecionada,
    )
    already_downloaded = (
        st.session_state.get("student_pdf_downloaded_ctx") == current_ctx
    )
    generating = "student_pdf_future" in st.session_state

    st.sidebar.divider()
    if st.sidebar.button(
        "\U0001f4c4 Gerar PDF do Aluno",
        width="stretch",
        disabled=already_downloaded or generating,
        help=(
            "Relatório já gerado para este aluno. Altere os filtros para gerar outro."
            if already_downloaded
            else None
        ),
    ):
        st.session_state.pop("student_pdf_report", None)
        st.session_state["student_pdf_context_key"] = current_ctx
        st.session_state["student_pdf_filename"] = _build_student_pdf_filename(
            aluno_selecionado,
            turma_selecionada if turma_selecionada != "Todas" else "",
            seg_selecionado if seg_selecionado != "Todos" else "",
        )
        if "pdf_executor" not in st.session_state:
            st.session_state["pdf_executor"] = ThreadPoolExecutor(max_workers=1)

        st.session_state["student_pdf_future"] = st.session_state[
            "pdf_executor"
        ].submit(
            generate_student_report,
            profile=profile,
            answer_key_df=selected_key_df,
            enriched_question_summary=enriched_q_summary,
            segmento=seg_selecionado if seg_selecionado != "Todos" else "",
        )

    with st.sidebar:
        _student_pdf_status_fragment()
    st.sidebar.divider()

    # -- Render student profile --
    st.title(f"\U0001f464 {aluno_selecionado}")
    st.caption(f"Turma: {profile['turma']} | Unidade: {profile['unidade']}")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("% Acertos", f"{profile['percent_correct']:.1f}%")
    col2.metric("Acertos", f"{profile['num_correct']}/{profile['num_questions']}")
    col3.metric("Média Turma", f"{profile['media_turma']:.1f}%")
    col4.metric(
        "Desvio",
        f"{profile['desvio_da_media']:+.1f} pp",
        delta=f"{profile['desvio_da_media']:+.1f}",
    )

    if profile["status"] == "Critico":
        st.error(
            f"\u26a0\ufe0f Aluno em situação CRÍTICA — "
            f"abaixo de 50% de acertos ({profile['percent_correct']:.1f}%)"
        )
    else:
        st.success(f"\u2705 Desempenho adequado ({profile['percent_correct']:.1f}%)")

    st.divider()

    # Response detail
    responses = profile.get("responses", {})
    if responses:
        st.subheader("\U0001f4cb Detalhamento das Respostas")
        q_labels = sorted(responses.keys(), key=lambda c: int(str(c)[1:]))
        resp_df = pd.DataFrame(
            [
                {
                    "Quest\u00e3o": q,
                    "Resultado": (
                        "\u2705 Acerto" if responses[q] == 1 else "\u274c Erro"
                    ),
                }
                for q in q_labels
            ]
        )
        st.dataframe(resp_df, width="stretch", hide_index=True)

    st.divider()

    # Missed descriptors
    if not enriched_q_summary.empty and "tags" in enriched_q_summary.columns:
        missed_q_nums = {int(q[1:]) for q, v in responses.items() if v == 0}
        if missed_q_nums and "question_number" in enriched_q_summary.columns:
            missed_rows = enriched_q_summary[
                enriched_q_summary["question_number"].isin(missed_q_nums)
            ]
            missed_tags: set[str] = set()
            for tags_list in missed_rows["tags"].dropna():
                if isinstance(tags_list, list):
                    for tag in tags_list:
                        tag_stripped = str(tag).strip()
                        if tag_stripped and tag_stripped.casefold() not in {
                            "portugu\u00eas",
                            "portugues",
                            "matem\u00e1tica",
                            "matematica",
                        }:
                            missed_tags.add(tag_stripped)

            if missed_tags:
                st.subheader("\U0001f534 Descritores com Erro")
                for tag in sorted(missed_tags):
                    st.write(f"- {tag}")

    # Render data source and upload at end of sidebar
    render_sidebar_data_source(load_result)


render_aluno_page()
