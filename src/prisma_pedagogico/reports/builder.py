"""Report builder — orchestrates sections into complete PDF documents.

Each ``generate_*_report()`` function receives pre-computed DataFrames and
metrics (produced by ``core/analysis.py``) and returns the PDF as ``bytes``
ready for ``st.download_button`` or file I/O.

This module NEVER imports Streamlit.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Mapping

import pandas as pd

from prisma_pedagogico.components.charts import (
    build_discipline_comparison_figure,
    build_discrimination_index_figure,
    build_gargalo_figure,
    build_performance_bands_figure,
    build_question_accuracy_figure,
    build_descriptor_performance_figure,
    build_student_question_heatmap,
)
from prisma_pedagogico.reports.sections import (
    ReportPDF,
    add_chart_image,
    add_data_table,
    add_identification_block,
    add_intro_text,
    add_kpi_block,
    add_lined_area,
    add_signature_block,
    add_text_block,
)

# ---------------------------------------------------------------------------
# Default paths
# ---------------------------------------------------------------------------

DEFAULT_ASSETS_DIR = Path(__file__).resolve().parents[3] / "data" / "reports" / "assets"
"""Path to ``data/reports/assets/`` relative to the project root."""


def _find_logo(assets_dir: Path | None = None) -> Path | None:
    """Return the first image file in the assets dir, or None."""
    search_dir = assets_dir or DEFAULT_ASSETS_DIR
    if not search_dir.is_dir():
        return None
    for ext in ("*.png", "*.jpg", "*.jpeg"):
        matches = sorted(search_dir.glob(ext))
        if matches:
            return matches[0]
    return None


# ---------------------------------------------------------------------------
# Turma report builder (Phase 1: minimal — header + KPIs + charts)
# ---------------------------------------------------------------------------


def generate_turma_report(
    *,
    df_filtrado: pd.DataFrame,
    metricas: Mapping[str, float | int],
    resumo_turmas: pd.DataFrame,
    resumo_questoes: pd.DataFrame,
    gargalo_summary: pd.DataFrame,
    faixas_desempenho: pd.DataFrame,
    comparativo_disciplinas: pd.DataFrame = pd.DataFrame(),
    resumo_descritores: pd.DataFrame = pd.DataFrame(),
    ranking: pd.DataFrame = pd.DataFrame(),
    discrimination_index: pd.DataFrame = pd.DataFrame(),
    segmento: str = "",
    turma: str = "",
    unidade: str = "",
    disciplina: str = "",
    quiz_version: str = "",
    school_name: str = "CED 01 \u2014 Centro Educacional 01",
    logo_path: str | Path | None = None,
    assets_dir: Path | None = None,
) -> bytes:
    """Generate a PDF report for a single turma.

    Args:
        df_filtrado: Filtered student response DataFrame.
        metricas: Output of ``build_response_dashboard_metrics()``.
        resumo_turmas: Output of ``build_turma_performance_summary()``.
        resumo_questoes: Enriched question summary (with disciplina/tags).
        gargalo_summary: Output of ``build_gargalo_summary()``.
        faixas_desempenho: Output of ``build_performance_band_distribution()``.
        comparativo_disciplinas: Output of ``build_discipline_comparison_by_turma()``.
        resumo_descritores: Output of ``build_descriptor_performance_summary()``.
        ranking: Output of ``build_student_ranking()``.
        discrimination_index: Output of ``build_discrimination_index()``.
        segmento: Segment label (e.g. "2").
        turma: Class label (e.g. "PDF1").
        unidade: Unit label.
        quiz_version: Quiz version string (e.g. "2026.1").
        school_name: Name displayed in the header.
        logo_path: Explicit path to logo image (overrides auto-discovery).
        assets_dir: Directory to search for logo if logo_path is None.

    Returns:
        PDF content as bytes.
    """
    # Resolve logo
    effective_logo = Path(logo_path) if logo_path else _find_logo(assets_dir)

    subtitle_parts = []
    if segmento:
        subtitle_parts.append(f"{segmento}\u00ba Segmento")
    if turma:
        subtitle_parts.append(f"Turma {turma}")
    if unidade:
        subtitle_parts.append(f"Unidade {unidade}")
    if disciplina:
        subtitle_parts.append(disciplina)
    subtitle = " \u00b7 ".join(subtitle_parts)

    pdf = ReportPDF(
        school_name=school_name,
        subtitle=subtitle,
        logo_path=effective_logo,
        orientation="P",
        unit="mm",
        format="A4",
    )
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # -- Identification block --
    id_fields: dict[str, str] = {}
    if segmento:
        id_fields["Segmento"] = f"{segmento}\u00ba Segmento EJA"
    if unidade:
        id_fields["Unidade"] = unidade
    if turma:
        id_fields["Turma"] = turma
    if quiz_version:
        id_fields["Avalia\u00e7\u00e3o"] = f"Diagn\u00f3stica {quiz_version}"
    if disciplina:
        id_fields["Disciplina"] = disciplina
    id_fields["N\u00ba de alunos avaliados"] = str(metricas.get("total_alunos", 0))
    num_q = (
        df_filtrado.columns.str.match(r"^Q\d+$").sum() if not df_filtrado.empty else 0
    )
    id_fields["Nº de questões"] = str(num_q)
    id_fields["Data de Geração"] = datetime.now().strftime("%d/%m/%Y às %H:%M")
    add_identification_block(pdf, id_fields)

    # -- Introductory text --
    add_intro_text(pdf)

    # -- KPIs --
    add_kpi_block(pdf, metricas)

    # -- Charts --
    # Performance bands
    fig_bands = build_performance_bands_figure(faixas_desempenho)
    if fig_bands is not None:
        add_chart_image(
            pdf,
            fig_bands,
            title="Distribui\u00e7\u00e3o por Faixas de Desempenho",
            caption=(
                "Cr\u00edtico: <50% \u00b7 Em desenvolvimento: 50\u201370% \u00b7 "
                "Adequado: 70\u201390% \u00b7 Avan\u00e7ado: >90%."
            ),
        )

    # Question accuracy
    fig_accuracy = build_question_accuracy_figure(resumo_questoes)
    if fig_accuracy is not None:
        add_chart_image(
            pdf,
            fig_accuracy,
            title="Acur\u00e1cia por Quest\u00e3o",
        )

    # Gargalos
    fig_gargalo = build_gargalo_figure(gargalo_summary)
    if fig_gargalo is not None:
        add_chart_image(
            pdf,
            fig_gargalo,
            title="Gargalos: Quest\u00f5es Cr\u00edticas",
            caption="Quest\u00f5es com menor taxa de acerto. Priorize interven\u00e7\u00e3o pedag\u00f3gica nestes t\u00f3picos.",
        )

    # Discipline comparison
    fig_disc = build_discipline_comparison_figure(comparativo_disciplinas)
    if fig_disc is not None:
        add_chart_image(
            pdf,
            fig_disc,
            title="Comparativo entre Disciplinas por Turma",
            caption="M\u00e9dias calculadas sobre as quest\u00f5es de cada disciplina conforme o gabarito.",
        )

    # Descriptor performance — split across pages for readability
    if not resumo_descritores.empty:
        _add_descriptor_pages(pdf, resumo_descritores)

    # -- Phase 2: Heatmap, Discrimination Index, Ranking --

    # Student × Question heatmap
    fig_heatmap = build_student_question_heatmap(df_filtrado)
    if fig_heatmap is not None:
        add_chart_image(
            pdf,
            fig_heatmap,
            title="Mapa de Acertos por Aluno",
            caption=(
                "Verde = acerto, vermelho = erro. "
                "Permite identificar padroes individuais e questoes sistematicamente erradas."
            ),
            height=max(400, len(df_filtrado) * 22 + 100),
        )

    # Discrimination index
    fig_disc_idx = build_discrimination_index_figure(discrimination_index)
    if fig_disc_idx is not None:
        add_chart_image(
            pdf,
            fig_disc_idx,
            title="Indice de Discriminacao por Questao",
            caption=(
                "Correlacao ponto-bisserial entre o acerto na questao e o desempenho total. "
                "Excelente >= 0.40 | Bom >= 0.30 | Aceitavel >= 0.20 | Fraco < 0.20."
            ),
        )

    # Ranking table
    if not ranking.empty:
        ranking_display = ranking.copy()
        display_cols = []
        col_labels: dict[str, str] = {
            "student_name": "Aluno",
            "turma": "Turma",
            "percent_correct": "% Acertos",
            "num_correct": "Acertos",
            "num_questions": "Total Q.",
            "media_turma": "Media Turma",
            "desvio_da_media": "Desvio",
            "status": "Status",
        }
        for col_name in col_labels:
            if col_name in ranking_display.columns:
                display_cols.append(col_name)

        ranking_display = ranking_display[display_cols].rename(columns=col_labels)

        # Format numeric columns
        for c in ["% Acertos", "Media Turma"]:
            if c in ranking_display.columns:
                ranking_display[c] = ranking_display[c].map(lambda v: f"{v:.1f}%")
        if "Desvio" in ranking_display.columns:
            ranking_display["Desvio"] = ranking_display["Desvio"].map(
                lambda v: f"{v:+.1f} pp"
            )

        add_data_table(
            pdf,
            ranking_display,
            title="Ranking Individual de Alunos",
            highlight_col="Status",
            highlight_colors={
                "Critico": (254, 226, 226),
                "Cr\u00edtico": (254, 226, 226),
            },
        )

    # -- Phase 3: Text intelligence --

    # Auto-generated summary
    summary_text = _build_auto_summary(
        metricas, gargalo_summary, ranking, faixas_desempenho
    )
    if summary_text:
        pdf.add_page()
        add_text_block(pdf, summary_text, title="Sintese do Desempenho")

    # Recommendations table
    recommendations = _build_recommendations(
        gargalo_summary, faixas_desempenho, ranking
    )
    if recommendations:
        _render_recommendations(pdf, recommendations)

    # Intervention space
    add_lined_area(pdf, title="Registro de Intervencoes Pedagogicas", num_lines=10)

    # Signatures
    add_signature_block(pdf)

    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# Descriptor performance — paginated
# ---------------------------------------------------------------------------

_DESCRIPTORS_PER_PAGE = 26


def _add_descriptor_pages(
    pdf: ReportPDF,
    resumo_descritores: pd.DataFrame,
) -> None:
    """Render descriptor performance charts split across multiple pages."""
    total = len(resumo_descritores)
    n_pages = (total + _DESCRIPTORS_PER_PAGE - 1) // _DESCRIPTORS_PER_PAGE

    for page_idx in range(n_pages):
        start = page_idx * _DESCRIPTORS_PER_PAGE
        end = min(start + _DESCRIPTORS_PER_PAGE, total)
        chunk = resumo_descritores.iloc[start:end]

        pdf.add_page()

        page_label = f" ({page_idx + 1}/{n_pages})" if n_pages > 1 else ""

        fig = build_descriptor_performance_figure(chunk)
        if fig is not None:
            # Descriptor labels are long — widen left margin for static export.
            # Reverse order so highest values appear at the top of the page.
            fig.update_layout(
                margin=dict(l=300),
                yaxis=dict(categoryorder="total descending"),
            )
            add_chart_image(
                pdf,
                fig,
                title=f"Desempenho por Descritor{page_label}",
                caption=(
                    (
                        "Descritores com menor m\u00e9dia de acerto indicam "
                        "habilidades com maior necessidade de refor\u00e7o."
                    )
                    if page_idx == n_pages - 1
                    else None
                ),
                height=max(400, len(chunk) * 40),
            )


# ---------------------------------------------------------------------------
# Auto-generated summary (Phase 3A)
# ---------------------------------------------------------------------------


def _build_auto_summary(
    metricas: Mapping[str, float | int],
    gargalo_summary: pd.DataFrame,
    ranking: pd.DataFrame,
    faixas_desempenho: pd.DataFrame,
) -> str:
    """Generate a textual summary of student performance."""
    parts: list[str] = []

    total = metricas.get("total_alunos", 0)
    media = metricas.get("media_acertos", 0)
    mediana = metricas.get("mediana_acertos", 0)

    parts.append(
        f"A turma avaliada possui {total} alunos, com media de acertos de "
        f"{media:.1f}% e mediana de {mediana:.1f}%."
    )

    # Performance bands breakdown
    if not faixas_desempenho.empty and "faixa" in faixas_desempenho.columns:
        band_totals = faixas_desempenho.groupby("faixa", observed=False)[
            "quantidade"
        ].sum()
        total_alunos_faixas = band_totals.sum()
        if total_alunos_faixas > 0:
            band_parts = []
            for band_name in ["Critico", "Cr\u00edtico"]:
                if band_name in band_totals.index:
                    n = int(band_totals[band_name])
                    pct = n / total_alunos_faixas * 100
                    band_parts.append(f"{n} alunos ({pct:.0f}%) na faixa Critica")
                    break
            for band_name in ["Avan\u00e7ado", "Avancado"]:
                if band_name in band_totals.index:
                    n = int(band_totals[band_name])
                    pct = n / total_alunos_faixas * 100
                    band_parts.append(f"{n} ({pct:.0f}%) na faixa Avancada")
                    break
            if band_parts:
                parts.append("Distribuicao: " + " e ".join(band_parts) + ".")

    # Gargalos
    if not gargalo_summary.empty and "question_number" in gargalo_summary.columns:
        worst = gargalo_summary.head(3)
        q_labels = [f"Q{int(q)}" for q in worst["question_number"]]
        parts.append(
            f"As questoes com menor taxa de acerto foram: {', '.join(q_labels)}. "
            "Essas questoes devem ser priorizadas em intervencoes pedagogicas."
        )

    # Critical students
    if not ranking.empty and "status" in ranking.columns:
        criticos = int((ranking["status"].isin(["Cr\u00edtico", "Critico"])).sum())
        if criticos:
            pct_crit = criticos / len(ranking) * 100
            parts.append(
                f"{criticos} alunos ({pct_crit:.0f}%) encontram-se abaixo do limiar "
                "critico de 50% de acertos e necessitam de acompanhamento diferenciado."
            )

    # Overall assessment
    if media >= 70:
        parts.append(
            "De forma geral, o desempenho da turma pode ser considerado adequado, "
            "mas e importante manter o foco nas questoes de maior dificuldade."
        )
    elif media >= 50:
        parts.append(
            "O desempenho da turma encontra-se em faixa intermediaria, "
            "indicando necessidade de reforco em topicos especificos."
        )
    else:
        parts.append(
            "O desempenho geral esta abaixo do esperado, sinalizando necessidade "
            "de intervencao pedagogica ampla e urgente."
        )

    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Recommendations (Phase 3B)
# ---------------------------------------------------------------------------


def _build_recommendations(
    gargalo_summary: pd.DataFrame,
    faixas_desempenho: pd.DataFrame,
    ranking: pd.DataFrame,
) -> list[dict[str, str]]:
    """Generate a list of actionable recommendations."""
    recs: list[dict[str, str]] = []

    # Recommend based on gargalos
    if not gargalo_summary.empty and "question_number" in gargalo_summary.columns:
        worst = gargalo_summary.head(3)
        q_labels = ", ".join(f"Q{int(q)}" for q in worst["question_number"])
        recs.append(
            {
                "Foco": "Questoes Criticas",
                "Recomendacao": (
                    f"Retomar os conteudos das questoes {q_labels} com atividades "
                    "diferenciadas e exercicios de fixacao."
                ),
                "Prioridade": "Alta",
            }
        )

    # Critical students
    if not ranking.empty and "status" in ranking.columns:
        criticos = int((ranking["status"].isin(["Cr\u00edtico", "Critico"])).sum())
        if criticos:
            recs.append(
                {
                    "Foco": "Alunos Criticos",
                    "Recomendacao": (
                        f"Planejar atendimento individualizado para os {criticos} "
                        "alunos abaixo de 50% de acertos, com atividades de "
                        "nivelamento e tutoria entre pares."
                    ),
                    "Prioridade": "Alta",
                }
            )

    # Performance bands recommendation
    if not faixas_desempenho.empty and "faixa" in faixas_desempenho.columns:
        band_totals = faixas_desempenho.groupby("faixa", observed=False)[
            "quantidade"
        ].sum()
        dev_count = 0
        for b in ["Em desenvolvimento"]:
            if b in band_totals.index:
                dev_count += int(band_totals[b])
        if dev_count > 0:
            recs.append(
                {
                    "Foco": "Em Desenvolvimento",
                    "Recomendacao": (
                        f"Os {dev_count} alunos na faixa 'Em desenvolvimento' (50-70%) "
                        "podem avancar para 'Adequado' com atividades dirigidas "
                        "aos descritores de maior dificuldade."
                    ),
                    "Prioridade": "Media",
                }
            )

    # General
    recs.append(
        {
            "Foco": "Acompanhamento",
            "Recomendacao": (
                "Registrar as acoes de intervencao realizadas e comparar "
                "resultados na proxima avaliacao diagnostica para medir evolucao."
            ),
            "Prioridade": "Media",
        }
    )

    return recs


def _render_recommendations(
    pdf: ReportPDF,
    recommendations: list[dict[str, str]],
) -> None:
    """Render the recommendations as a table."""
    df = pd.DataFrame(recommendations)
    usable_w = pdf.w - pdf.l_margin - pdf.r_margin
    add_data_table(
        pdf,
        df,
        title="Recomendacoes Pedagogicas",
        col_widths=[usable_w * 0.18, usable_w * 0.67, usable_w * 0.15],
        highlight_col="Prioridade",
        highlight_colors={
            "Alta": (254, 226, 226),
            "Media": (254, 243, 199),
        },
    )


# ---------------------------------------------------------------------------
# Student report builder (Phase 4B)
# ---------------------------------------------------------------------------


def generate_student_report(
    *,
    profile: dict,
    answer_key_df: pd.DataFrame = pd.DataFrame(),
    enriched_question_summary: pd.DataFrame = pd.DataFrame(),
    segmento: str = "",
    quiz_version: str = "",
    school_name: str = "CED 01 \u2014 Centro Educacional 01",
    logo_path: str | Path | None = None,
    assets_dir: Path | None = None,
) -> bytes:
    """Generate a PDF report for a single student.

    Args:
        profile: Output of ``build_student_performance_profile()``.
        answer_key_df: Answer key DataFrame for enrichment.
        enriched_question_summary: Enriched question summary for descriptor info.
        segmento: Segment label.
        quiz_version: Quiz version string.
        school_name: Name displayed in the header.
        logo_path: Explicit path to logo image.
        assets_dir: Directory to search for logo.

    Returns:
        PDF content as bytes.
    """
    student_name = profile.get("student_name", "Aluno")
    turma = profile.get("turma", "")
    unidade = profile.get("unidade", "")

    effective_logo = Path(logo_path) if logo_path else _find_logo(assets_dir)

    subtitle_parts = [f"Aluno: {student_name}"]
    if segmento:
        subtitle_parts.append(f"{segmento}\u00ba Segmento")
    if turma:
        subtitle_parts.append(f"Turma {turma}")
    subtitle = " \u00b7 ".join(subtitle_parts)

    pdf = ReportPDF(
        school_name=school_name,
        report_title="Relatorio Individual de Desempenho",
        subtitle=subtitle,
        logo_path=effective_logo,
        orientation="P",
        unit="mm",
        format="A4",
    )
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # -- Identification --
    id_fields: dict[str, str] = {"Aluno": student_name}
    if segmento:
        id_fields["Segmento"] = f"{segmento}\u00ba Segmento EJA"
    if unidade:
        id_fields["Unidade"] = unidade
    if turma:
        id_fields["Turma"] = turma
    if quiz_version:
        id_fields["Avalia\u00e7\u00e3o"] = f"Diagn\u00f3stica {quiz_version}"
    id_fields["Nº de questões"] = str(profile.get("num_questions", 0))
    id_fields["Data de Geração"] = datetime.now().strftime("%d/%m/%Y às %H:%M")
    add_identification_block(pdf, id_fields)

    # -- KPIs --
    from prisma_pedagogico.reports.sections import add_section_heading

    add_section_heading(pdf, "Desempenho Individual")

    cards = [
        ("% Acertos", f"{profile.get('percent_correct', 0):.1f}%"),
        ("Acertos", str(profile.get("num_correct", 0))),
        ("Media Turma", f"{profile.get('media_turma', 0):.1f}%"),
        ("Desvio", f"{profile.get('desvio_da_media', 0):+.1f} pp"),
    ]

    card_w = (pdf.w - pdf.l_margin - pdf.r_margin) / len(cards)
    start_y = pdf.get_y()

    for i, (label, value) in enumerate(cards):
        x = pdf.l_margin + i * card_w

        # Status-based color
        if i == 0 and profile.get("status") == "Critico":
            pdf.set_fill_color(254, 226, 226)
        else:
            pdf.set_fill_color(245, 245, 245)
        pdf.rect(x + 1, start_y, card_w - 2, 16, style="F")

        pdf.set_xy(x + 1, start_y + 1)
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(card_w - 2, 8, value, align="C")

        pdf.set_xy(x + 1, start_y + 9)
        pdf.set_font("Helvetica", "", 7)
        pdf.cell(card_w - 2, 5, label, align="C")

    pdf.set_y(start_y + 20)

    # Status text
    status = profile.get("status", "Adequado")
    if status == "Critico":
        add_text_block(
            pdf,
            f"O aluno {student_name} encontra-se ABAIXO do limiar critico de 50% "
            f"de acertos ({profile.get('percent_correct', 0):.1f}%). "
            "E necessario acompanhamento diferenciado e intervencao pedagogica urgente.",
        )
    else:
        add_text_block(
            pdf,
            f"O aluno {student_name} encontra-se com desempenho "
            f"{'acima' if profile.get('desvio_da_media', 0) >= 0 else 'abaixo'} "
            f"da media da turma ({profile.get('media_turma', 0):.1f}%).",
        )

    # -- Response detail table --
    responses = profile.get("responses", {})
    if responses:
        q_labels = sorted(responses.keys(), key=lambda c: int(str(c)[1:]))
        # Split into rows of 10 for readability
        chunk_size = 10
        table_rows = []
        for start in range(0, len(q_labels), chunk_size):
            chunk = q_labels[start : start + chunk_size]
            header_row = {f"col{i}": q for i, q in enumerate(chunk)}
            value_row = {
                f"col{i}": ("Acerto" if responses[q] == 1 else "Erro")
                for i, q in enumerate(chunk)
            }
            table_rows.append((header_row, value_row, chunk))

        add_section_heading(pdf, "Detalhamento das Respostas")
        for header_row, value_row, chunk in table_rows:
            usable_w = pdf.w - pdf.l_margin - pdf.r_margin
            col_w = usable_w / len(chunk)

            # Question headers
            pdf.set_font("Helvetica", "B", 7)
            pdf.set_fill_color(37, 99, 235)
            pdf.set_text_color(255, 255, 255)
            for q in chunk:
                pdf.cell(col_w, 6, q, border=1, fill=True, align="C")
            pdf.ln()
            pdf.set_text_color(0, 0, 0)

            # Values
            pdf.set_font("Helvetica", "", 7)
            for q in chunk:
                val = responses[q]
                if val == 1:
                    pdf.set_fill_color(220, 252, 231)
                else:
                    pdf.set_fill_color(254, 226, 226)
                pdf.cell(
                    col_w,
                    6,
                    "Acerto" if val == 1 else "Erro",
                    border=1,
                    fill=True,
                    align="C",
                )
            pdf.ln()
            pdf.ln(2)

    # -- Descriptors the student missed --
    if (
        not enriched_question_summary.empty
        and "tags" in enriched_question_summary.columns
    ):
        missed_q_nums = {int(q[1:]) for q, v in responses.items() if v == 0}
        if missed_q_nums and "question_number" in enriched_question_summary.columns:
            missed_rows = enriched_question_summary[
                enriched_question_summary["question_number"].isin(missed_q_nums)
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
                missed_df = pd.DataFrame(
                    {"Descritor / Habilidade": sorted(missed_tags)}
                )
                add_data_table(
                    pdf,
                    missed_df,
                    title="Descritores com Erro",
                )

    # -- Personalized recommendations --
    recs_text_parts: list[str] = []
    if profile.get("status") == "Critico":
        recs_text_parts.append(
            "- Priorizar atendimento individualizado com atividades de nivelamento"
        )
    missed_count = sum(1 for v in responses.values() if v == 0)
    if missed_count > 0:
        recs_text_parts.append(
            f"- Retomar os conteudos das {missed_count} questoes erradas com "
            "exercicios de fixacao e abordagens alternativas"
        )
    if profile.get("desvio_da_media", 0) < -10:
        recs_text_parts.append(
            "- Considerar tutoria entre pares com alunos de melhor desempenho"
        )
    recs_text_parts.append("- Acompanhar evolucao na proxima avaliacao diagnostica")

    if recs_text_parts:
        add_text_block(
            pdf,
            "\n".join(recs_text_parts),
            title="Recomendacoes",
        )

    # -- Intervention space --
    add_lined_area(pdf, title="Registro de Intervencoes", num_lines=6)

    # -- Signature --
    add_signature_block(pdf, roles=["Professor(a)"])

    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# Batch ZIP generator (Phase 4C)
# ---------------------------------------------------------------------------


def generate_batch_turmas_zip(
    *,
    df: pd.DataFrame,
    answer_key_df: pd.DataFrame = pd.DataFrame(),
    segmento: str = "",
    unidade: str = "",
    disciplina: str = "",
    quiz_version: str = "",
    school_name: str = "CED 01 \u2014 Centro Educacional 01",
    logo_path: str | Path | None = None,
    assets_dir: Path | None = None,
) -> bytes:
    """Generate a ZIP file containing one turma PDF per unique turma.

    Args:
        df: Student response DataFrame (may contain multiple turmas).
        answer_key_df: Answer key for enrichment.
        segmento: Segment label.
        unidade: Unit label.
        disciplina: Discipline filter already applied.
        quiz_version: Quiz version string.
        school_name: Name for the header.
        logo_path: Explicit logo path.
        assets_dir: Directory for logo auto-discovery.

    Returns:
        ZIP file content as bytes.
    """
    from prisma_pedagogico.core.analysis import (
        build_descriptor_performance_summary,
        build_discrimination_index as _build_disc_idx,
        build_gargalo_summary,
        build_performance_band_distribution,
        build_question_accuracy_summary,
        build_response_dashboard_metrics,
        build_student_ranking,
        build_turma_performance_summary,
        enrich_question_summary_with_answer_key,
        build_discipline_comparison_by_turma,
        filter_student_responses,
    )

    turma_col = "turma" if "turma" in df.columns else "external_id"
    turmas = sorted(df[turma_col].dropna().unique())

    buf = io.BytesIO()
    today_str = date.today().strftime("%Y%m%d")

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for turma_name in turmas:
            turma_str = str(turma_name)
            df_turma = filter_student_responses(
                df,
                segmento=segmento or "Todos",
                unidade=unidade or "Todas",
                turma=turma_str,
            )
            if df_turma.empty:
                continue

            metricas = build_response_dashboard_metrics(df_turma)
            resumo_questoes = build_question_accuracy_summary(df_turma)
            resumo_turmas = build_turma_performance_summary(df_turma)
            faixas = build_performance_band_distribution(df_turma)

            resumo_descritores = pd.DataFrame()
            comparativo = pd.DataFrame()
            if not answer_key_df.empty and not resumo_questoes.empty:
                resumo_questoes = enrich_question_summary_with_answer_key(
                    resumo_questoes, answer_key_df
                )
                resumo_descritores = build_descriptor_performance_summary(
                    resumo_questoes
                )
                if not disciplina:
                    comparativo = build_discipline_comparison_by_turma(
                        df_turma, answer_key_df
                    )

            gargalo = build_gargalo_summary(resumo_questoes)
            ranking = build_student_ranking(df_turma)
            disc_idx = _build_disc_idx(df_turma)

            pdf_bytes = generate_turma_report(
                df_filtrado=df_turma,
                metricas=metricas,
                resumo_turmas=resumo_turmas,
                resumo_questoes=resumo_questoes,
                gargalo_summary=gargalo,
                faixas_desempenho=faixas,
                comparativo_disciplinas=comparativo,
                resumo_descritores=resumo_descritores,
                ranking=ranking,
                discrimination_index=disc_idx,
                segmento=segmento,
                turma=turma_str,
                unidade=unidade,
                disciplina=disciplina,
                quiz_version=quiz_version,
                school_name=school_name,
                logo_path=logo_path,
                assets_dir=assets_dir,
            )

            # Build filename
            parts = ["relatorio_diag"]
            if segmento:
                parts.append(f"seg{segmento}")
            parts.append(turma_str)
            if unidade:
                parts.append(unidade)
            parts.append(today_str)
            filename = "_".join(parts) + ".pdf"

            zf.writestr(filename, pdf_bytes)

    return buf.getvalue()
