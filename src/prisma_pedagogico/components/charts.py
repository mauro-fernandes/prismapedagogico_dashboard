"""Plotly chart rendering helpers.

Each active chart has a ``build_*_figure()`` function that returns a pure
``plotly.graph_objects.Figure`` (no Streamlit dependency) and a corresponding
``render_*()`` that adds Streamlit chrome (subheader, captions) and calls
``st.plotly_chart()``.  The split allows the PDF export pipeline to reuse
figures via ``fig.to_image()`` without importing Streamlit.
"""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import streamlit as st

from prisma_pedagogico.core.analysis import count_habilidades


# ---------------------------------------------------------------------------
# Unidade performance bar
# ---------------------------------------------------------------------------


def build_unidade_performance_figure(unidade_summary: pd.DataFrame) -> go.Figure | None:
    """Build a bar chart of average performance by unidade.

    Returns None when data is insufficient.
    """
    if unidade_summary.empty:
        return None

    x_column = "unidade" if "unidade" in unidade_summary.columns else "class_name"
    if x_column not in unidade_summary.columns:
        return None

    fig = px.bar(
        unidade_summary,
        x=x_column,
        y="media_acertos",
        text=unidade_summary["media_acertos"].map(lambda value: f"{value:.1f}%"),
        color="media_acertos",
        color_continuous_scale=px.colors.sequential.Blues,
    )
    fig.update_layout(
        yaxis_title="Percentual médio de acertos (%)",
        xaxis_title="Unidades",
        yaxis_range=[0, 100],
        coloraxis_showscale=False,
    )
    return fig


def render_unidade_performance_bar(unidade_summary: pd.DataFrame) -> None:
    """Render the average performance by unidade."""

    st.subheader("Média de acertos por unidade", anchor="unidades")
    fig = build_unidade_performance_figure(unidade_summary)
    if fig is None:
        st.info("Nenhuma unidade encontrada para o filtro selecionado.")
        return
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Turma performance box
# ---------------------------------------------------------------------------


def build_turma_performance_box_figure(df_filtrado: pd.DataFrame) -> go.Figure | None:
    """Build a box plot of percent_correct distribution by turma.

    Returns None when turma column is missing.
    """
    x_column = "turma" if "turma" in df_filtrado.columns else "external_id"
    if x_column not in df_filtrado.columns:
        return None

    fig = px.box(
        df_filtrado,
        x=x_column,
        y="percent_correct",
        color=x_column,
        points="all",
        hover_data=["student_name", "num_correct"],
    )
    fig.update_layout(
        yaxis_title="Percentual de acertos (%)",
        xaxis_title="Turmas",
        showlegend=False,
    )
    fig.update_yaxes(range=[0, 100])
    return fig


def render_turma_performance_box(df_filtrado: pd.DataFrame) -> None:
    """Render the distribution of percent correct by turma."""

    st.subheader("Distribuição de acertos por turma", anchor="dispersao")
    fig = build_turma_performance_box_figure(df_filtrado)
    if fig is None:
        st.info("Nenhuma turma encontrada para o filtro selecionado.")
        return
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Turma performance bar
# ---------------------------------------------------------------------------


def build_turma_performance_figure(turma_summary: pd.DataFrame) -> go.Figure | None:
    """Build a bar chart of average performance by turma.

    Returns None when data is insufficient.
    """
    if turma_summary.empty:
        return None

    x_column = "turma" if "turma" in turma_summary.columns else "external_id"
    if x_column not in turma_summary.columns:
        return None

    fig = px.bar(
        turma_summary,
        x=x_column,
        y="media_acertos",
        text=turma_summary["media_acertos"].map(lambda value: f"{value:.1f}%"),
        color="media_acertos",
        color_continuous_scale=px.colors.sequential.Greens,
    )
    fig.update_layout(
        yaxis_title="Percentual médio de acertos (%)",
        xaxis_title="Turmas",
        yaxis_range=[0, 100],
        coloraxis_showscale=False,
    )
    return fig


def render_turma_performance_bar(turma_summary: pd.DataFrame) -> None:
    """Render the average performance by turma."""

    st.subheader("Média de acertos por turma", anchor="turmas")
    fig = build_turma_performance_figure(turma_summary)
    if fig is None:
        st.info("Nenhuma turma encontrada para o filtro selecionado.")
        return
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Question accuracy bar
# ---------------------------------------------------------------------------


def build_question_accuracy_figure(question_summary: pd.DataFrame) -> go.Figure | None:
    """Build a bar chart of per-question accuracy.

    Returns None when question_summary is empty.
    """
    if question_summary.empty:
        return None

    chart_df = question_summary.copy()
    chart_df["question_label"] = chart_df["question_number"].apply(
        lambda value: f"Q{int(value)}"
    )
    if "disciplina" in chart_df.columns:
        color_column = "disciplina"
        color_map = {"Português": "#2563eb", "Matemática": "#dc2626"}
    else:
        color_column = None
        color_map = None

    fig = px.bar(
        chart_df,
        x="question_label",
        y="percentual_acerto",
        color=color_column,
        color_discrete_map=color_map,
        text=chart_df["percentual_acerto"].map(lambda value: f"{value:.0f}%"),
    )
    if color_column is None:
        fig.update_traces(marker_color="#3b82f6")
    fig.update_layout(
        yaxis_title="Percentual de acerto (%)",
        xaxis_title="Questões",
        yaxis_range=[0, 100],
        legend_title_text="Disciplina",
    )
    return fig


def render_question_accuracy_bar(question_summary: pd.DataFrame) -> None:
    """Render the per-question accuracy bar chart."""

    st.subheader("🎯 Acurácia por questão", anchor="acuracia")
    fig = build_question_accuracy_figure(question_summary)
    if fig is None:
        st.info("Nenhuma coluna de questão foi encontrada para gerar o gráfico.")
        return
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Gargalo (bottleneck) bar
# ---------------------------------------------------------------------------


def build_gargalo_figure(gargalo_summary: pd.DataFrame) -> go.Figure | None:
    """Build a bar chart of worst-performing questions.

    Returns None when data is empty.
    """
    if gargalo_summary.empty:
        return None

    chart_df = gargalo_summary.copy()
    chart_df["question_label"] = chart_df["question_number"].apply(
        lambda value: f"Q{int(value)}"
    )

    if "disciplina" in chart_df.columns:
        chart_df["disciplina"] = chart_df["disciplina"].fillna("")
        color_column = "disciplina"
        color_map = {"Português": "#1e40af", "Matemática": "#dc2626"}
    else:
        color_column = None
        color_map = None

    fig = px.bar(
        chart_df,
        x="question_label",
        y="percentual_acerto",
        color=color_column,
        color_discrete_map=color_map,
        text=chart_df["percentual_acerto"].map(lambda value: f"{value:.0f}%"),
    )
    if color_column is None:
        fig.update_traces(marker_color="#ef4444")
    fig.update_layout(
        yaxis_title="Percentual de acerto (%)",
        xaxis_title="Questões",
        yaxis_range=[0, 100],
        legend_title_text="Disciplina",
    )
    # fig.update_traces(marker_line_color="darkred", marker_line_width=1.5)
    return fig


def render_gargalo_bar(gargalo_summary: pd.DataFrame) -> None:
    """Render a bar chart highlighting the worst-performing questions (gargalos)."""

    st.subheader("🚨 Gargalos: Questões Críticas", anchor="gargalos")
    fig = build_gargalo_figure(gargalo_summary)
    if fig is None:
        st.info("Nenhum dado de questão disponível para identificar gargalos.")
        return
    st.caption(
        "Questões com menor taxa de acerto. Priorize intervenção pedagógica nestes tópicos."
    )
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Performance bands (stacked bar)
# ---------------------------------------------------------------------------


def build_performance_bands_figure(band_distribution: pd.DataFrame) -> go.Figure | None:
    """Build a stacked bar chart of performance bands per turma.

    Returns None when data is empty.
    """
    if band_distribution.empty:
        return None

    color_map = {
        "Crítico": "#dc2626",
        "Em desenvolvimento": "#f59e0b",
        "Adequado": "#3b82f6",
        "Avançado": "#16a34a",
    }

    fig = px.bar(
        band_distribution,
        x="turma",
        y="percentual",
        color="faixa",
        color_discrete_map=color_map,
        text=band_distribution.apply(
            lambda r: f"{r['quantidade']}" if r["quantidade"] > 0 else "", axis=1
        ),
        category_orders={
            "faixa": ["Crítico", "Em desenvolvimento", "Adequado", "Avançado"],
        },
    )
    fig.update_layout(
        yaxis_title="Percentual de alunos (%)",
        xaxis_title="Turmas",
        yaxis_range=[0, 100],
        legend_title_text="Faixa",
        barmode="stack",
        xaxis_title_standoff=45,
    )
    fig.update_traces(textposition="inside")
    return fig


def render_performance_bands_bar(band_distribution: pd.DataFrame) -> None:
    """Render a stacked bar chart of student performance bands per turma."""

    st.subheader("📶 Distribuição por Faixas de Desempenho", anchor="faixas")
    fig = build_performance_bands_figure(band_distribution)
    if fig is None:
        st.info("Nenhum dado disponível para gerar a distribuição por faixas.")
        return
    st.caption(
        "Crítico: <50% · Em desenvolvimento: 50–70% · Adequado: 70–90% · Avançado: >90%. "
        "Os números dentro das barras indicam a quantidade de alunos."
    )
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Discipline comparison by turma
# ---------------------------------------------------------------------------


def build_discipline_comparison_figure(comparison: pd.DataFrame) -> go.Figure | None:
    """Build a grouped bar chart comparing Português vs Matemática per turma.

    Returns None when data is empty.
    """
    if comparison.empty:
        return None

    fig = px.bar(
        comparison,
        x="turma",
        y="media_acerto",
        color="disciplina",
        barmode="group",
        color_discrete_map={"Português": "#2563eb", "Matemática": "#dc2626"},
        text=comparison["media_acerto"].map(lambda v: f"{v:.0f}%"),
    )
    fig.update_layout(
        yaxis_title="Percentual médio de acerto (%)",
        xaxis_title="Turmas",
        yaxis_range=[0, 100],
        legend_title_text="Disciplina",
    )
    fig.update_traces(textposition="outside")
    return fig


def render_discipline_comparison_by_turma(comparison: pd.DataFrame) -> None:
    """Render a grouped bar chart comparing Português vs Matemática per turma."""

    st.subheader("📊 Comparativo entre Disciplinas por Turma", anchor="disciplinas")
    fig = build_discipline_comparison_figure(comparison)
    if fig is None:
        st.info(
            'Comparativo indisponível. Selecione um segmento específico ou limpe o filtro _disciplina_ ("Todas").'
        )
        return
    st.caption(
        "Médias calculadas apenas sobre as questões de cada disciplina conforme o gabarito."
    )
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Descriptor performance (horizontal bar)
# ---------------------------------------------------------------------------


def build_descriptor_performance_figure(
    descriptor_summary: pd.DataFrame,
) -> go.Figure | None:
    """Build a horizontal bar chart of performance by educational descriptor.

    Returns None when data is empty.
    """
    if descriptor_summary.empty:
        return None

    chart_df = descriptor_summary.copy()

    # Build hover customdata — include num_questoes and pior_questao when present.
    customdata_cols = []
    hover_parts = ["<b>%{y}</b>", "Média de acerto: %{x:.1f}%"]
    if "num_questoes" in chart_df.columns:
        customdata_cols.append("num_questoes")
        hover_parts.append("Questões vinculadas: %{customdata[0]}")
    if "pior_questao" in chart_df.columns:
        customdata_cols.append("pior_questao")
        idx = len(customdata_cols) - 1
        hover_parts.append(f"Pior questão: Q%{{customdata[{idx}]}}")

    fig = px.bar(
        chart_df,
        x="media_acerto",
        y="descritor",
        orientation="h",
        text=chart_df["media_acerto"].map(lambda value: f"{value:.0f}%"),
        color="media_acerto",
        color_continuous_scale=px.colors.diverging.RdYlGn,
        range_color=[0, 100],
    )

    if customdata_cols:
        fig.update_traces(
            customdata=chart_df[customdata_cols].values,
            hovertemplate="<br>".join(hover_parts) + "<extra></extra>",
        )

    fig.update_layout(
        xaxis_title="Percentual médio de acerto (%)",
        yaxis_title="Descritor",
        xaxis_range=[0, 100],
        coloraxis_showscale=False,
        height=max(300, len(chart_df) * 45),
        yaxis={"categoryorder": "total ascending"},
    )
    fig.update_traces(textposition="outside")
    return fig


def render_descriptor_performance_bar(descriptor_summary: pd.DataFrame) -> None:
    """Render a horizontal bar chart of performance by educational descriptor."""

    st.subheader("📚 Desempenho por Descritor", anchor="descritores")
    fig = build_descriptor_performance_figure(descriptor_summary)
    if fig is None:
        st.info(
            "Nenhum descritor disponível. Selecione um segmento específico com gabarito enriquecido com tags."
        )
        return
    st.caption(
        "Descritores com menor média de acerto indicam habilidades com maior necessidade de reforço pedagógico."
    )
    st.plotly_chart(fig, width="stretch")


# ---------------------------------------------------------------------------
# Student × Question heatmap
# ---------------------------------------------------------------------------


def build_student_question_heatmap(
    df: pd.DataFrame,
) -> go.Figure | None:
    """Build a heatmap of student (rows) vs question (columns) showing hits/misses.

    Args:
        df: Filtered student response DataFrame with Q-columns and student_name.

    Returns:
        A Plotly Figure with a green/red heatmap, or None when data is empty.
    """
    import re

    if df.empty or "student_name" not in df.columns:
        return None

    q_cols = sorted(
        [c for c in df.columns if re.fullmatch(r"Q\d+", str(c))],
        key=lambda c: int(str(c)[1:]),
    )
    if not q_cols:
        return None

    work = df[["student_name"] + q_cols].copy()
    work = work.sort_values("student_name")
    for c in q_cols:
        work[c] = pd.to_numeric(work[c], errors="coerce").fillna(0).astype(int)

    z = work[q_cols].values
    y_labels = work["student_name"].tolist()
    x_labels = q_cols

    fig = go.Figure(
        data=go.Heatmap(
            z=z,
            x=x_labels,
            y=y_labels,
            colorscale=[[0, "#ef4444"], [1, "#22c55e"]],
            zmin=0,
            zmax=1,
            showscale=False,
            hovertemplate="Aluno: %{y}<br>Questão: %{x}<br>Acerto: %{z}<extra></extra>",
        )
    )
    fig.update_layout(
        xaxis_title="Questão",
        yaxis_title="Aluno",
        yaxis=dict(autorange="reversed"),
        height=max(300, len(y_labels) * 22 + 100),
        margin=dict(l=150),
    )
    return fig


# ---------------------------------------------------------------------------
# Discrimination index bar
# ---------------------------------------------------------------------------


def build_discrimination_index_figure(
    disc_index: pd.DataFrame,
) -> go.Figure | None:
    """Build a bar chart showing the discrimination index per question.

    Args:
        disc_index: Output of ``build_discrimination_index()``.

    Returns:
        A Plotly bar chart or None when data is empty.
    """
    if disc_index.empty:
        return None

    chart_df = disc_index.copy()
    chart_df["question_label"] = "Q" + chart_df["question_number"].astype(str)

    color_map = {
        "Excelente": "#22c55e",
        "Bom": "#3b82f6",
        "Aceitavel": "#f59e0b",
        "Fraco": "#ef4444",
    }
    chart_df["cor"] = chart_df["classificacao"].map(color_map).fillna("#9ca3af")

    fig = go.Figure(
        data=go.Bar(
            x=chart_df["question_label"],
            y=chart_df["indice_discriminacao"],
            marker_color=chart_df["cor"],
            text=chart_df["indice_discriminacao"].map(lambda v: f"{v:.2f}"),
            textposition="outside",
            hovertemplate=(
                "Questão: %{x}<br>" "Índice: %{y:.3f}<br>" "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        xaxis_title="Questão",
        yaxis_title="Índice de Discriminação",
        yaxis_range=[-0.5, 1.0],
        height=400,
    )

    # Reference lines
    fig.add_hline(
        y=0.40,
        line_dash="dot",
        line_color="#22c55e",
        annotation_text="Excelente (≥0.40)",
    )
    fig.add_hline(
        y=0.30, line_dash="dot", line_color="#3b82f6", annotation_text="Bom (≥0.30)"
    )
    fig.add_hline(
        y=0.20,
        line_dash="dot",
        line_color="#f59e0b",
        annotation_text="Aceitável (≥0.20)",
    )

    return fig


def render_student_ranking_table(ranking: pd.DataFrame) -> None:
    """Render an interactive student ranking table with visual indicators.

    Args:
        ranking: Output of build_student_ranking(). Expected columns:
            student_name, turma, percent_correct, num_correct, num_questions,
            media_turma, desvio_da_media, status. Optional: unidade.
    """
    st.subheader("🏁 Ranking de Desempenho dos Alunos", anchor="ranking")
    if ranking.empty:
        st.info("Nenhum dado de aluno disponível para o filtro selecionado.")
        return

    display = ranking.copy()

    if "status" in display.columns:
        status_labels = {
            "critico": "🔴 Crítico",
            "crítico": "🔴 Crítico",
            "atencao": "🟠 Atenção",
            "atenção": "🟠 Atenção",
            "em desenvolvimento": "🟠 Atenção",
            "adequado": "🟢 Adequado",
            "avancado": "🔵 Avançado",
            "avançado": "🔵 Avançado",
        }
        display["status"] = (
            display["status"]
            .fillna("")
            .astype(str)
            .str.strip()
            .str.lower()
            .map(status_labels)
            .fillna("⚪ Não classificado")
        )

    # Build a text-based visual bar for % Acertos (ProgressColumn color
    # is hardcoded by Streamlit and cannot be overridden).
    if "percent_correct" in display.columns:
        display["percent_bar"] = display["percent_correct"].apply(
            lambda v: (
                "█" * int(round(v / 5)) + "░" * (20 - int(round(v / 5)))
                if pd.notna(v)
                else ""
            )
        )
        display["pct_label"] = display["percent_correct"].apply(
            lambda v: f"{v:.1f}%" if pd.notna(v) else ""
        )

    # Format for display
    col_config = {
        "student_name": st.column_config.TextColumn("Aluno"),
        "turma": st.column_config.TextColumn("Turma"),
        "percent_bar": st.column_config.TextColumn("Acertos"),
        "pct_label": st.column_config.TextColumn("%"),
        "num_correct": st.column_config.NumberColumn("Nº acertos", format="%d"),
        "num_questions": st.column_config.NumberColumn("Total Questões", format="%d"),
        "media_turma": st.column_config.NumberColumn("Média Turma", format="%.1f%%"),
        "desvio_da_media": st.column_config.NumberColumn(
            "Desvio da Média",
            format="%+.1f pp",
            help="Diferença em pontos percentuais em relação à média da turma",
        ),
        "status": st.column_config.TextColumn("Status"),
    }

    visible_cols = [
        c
        for c in [
            "student_name",
            "turma",
            "percent_bar",
            "pct_label",
            "num_correct",
            "num_questions",
            "media_turma",
            "desvio_da_media",
            "status",
        ]
        if c in display.columns
    ]

    total = len(display)
    if "status" in display.columns and total:
        criticos = int((display["status"] == "🔴 Crítico").sum())
        atencao = int((display["status"] == "🟠 Atenção").sum())
        adequados = int((display["status"] == "🟢 Adequado").sum())
        avancados = int((display["status"] == "🔵 Avançado").sum())
        st.caption(
            "Distribuição de status: "
            f"🔴 Crítico: {criticos} · "
            f"🟠 Atenção: {atencao} · "
            f"🟢 Adequado: {adequados} · "
            f"🔵 Avançado: {avancados}"
        )

    st.dataframe(
        display[visible_cols],
        column_config=col_config,
        width="stretch",
        hide_index=True,
        height=min(600, 40 + 35 * len(display)),
    )


# ---------------------------------------------------------------------------
# Legacy functions (old aggregated schema — kept for backward compat)
# ---------------------------------------------------------------------------


def render_discipline_comparison_bar(df_filtrado: pd.DataFrame) -> None:
    """Render the Portuguese vs Mathematics comparison bar chart (legacy schema)."""

    st.subheader("Comparativo entre Disciplinas (Português vs Matemática)")
    df_melted = df_filtrado.melt(
        id_vars=["Turma"],
        value_vars=["Media_Portugues", "Media_Matematica"],
        var_name="Disciplina",
        value_name="Média",
    )
    df_melted["Disciplina"] = df_melted["Disciplina"].replace(
        {"Media_Portugues": "Português", "Media_Matematica": "Matemática"}
    )

    fig_barras = px.bar(
        df_melted,
        x="Turma",
        y="Média",
        color="Disciplina",
        barmode="group",
        color_discrete_map={"Português": "#3498db", "Matemática": "#e74c3c"},
        text_auto=True,
    )
    fig_barras.update_layout(
        yaxis_title="Percentagem de Acertos (%)",
        xaxis_title="Turmas",
        yaxis_range=[0, 100],
    )
    st.plotly_chart(fig_barras, width="stretch")


def render_unit_performance_box(df_filtrado: pd.DataFrame) -> None:
    """Render the performance dispersion box chart by unit (legacy schema)."""

    st.subheader("Dispersão de Desempenho por Unidade")
    fig_box = px.box(
        df_filtrado,
        x="Unidade",
        y="Media_Global",
        color="Unidade",
        points="all",
        hover_data=["Turma"],
    )
    fig_box.update_layout(
        yaxis_title="Média Global (%)",
        xaxis_title="Unidades Prisionais",
        yaxis_range=[0, 100],
    )
    st.plotly_chart(fig_box, width="stretch")


def render_critical_skills_pies(df_filtrado: pd.DataFrame) -> None:
    """Render the critical skill pie charts for Portuguese and Mathematics (legacy schema)."""

    st.subheader("Gargalos Críticos: Onde intervir amanhã?")
    col_gargalo1, col_gargalo2 = st.columns(2)

    with col_gargalo1:
        st.markdown("**Língua Portuguesa**")
        contagem_port = count_habilidades(df_filtrado, "Pior_Habilidade_Port")
        fig_port = px.pie(
            contagem_port,
            values="Nº de Turmas Afetadas",
            names="Habilidade Crítica",
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.Blues_r,
        )
        st.plotly_chart(fig_port, width="stretch")

    with col_gargalo2:
        st.markdown("**Matemática**")
        contagem_mat = count_habilidades(df_filtrado, "Pior_Habilidade_Mat")
        fig_mat = px.pie(
            contagem_mat,
            values="Nº de Turmas Afetadas",
            names="Habilidade Crítica",
            hole=0.4,
            color_discrete_sequence=px.colors.sequential.Reds_r,
        )
        st.plotly_chart(fig_mat, width="stretch")


# ---------------------------------------------------------------------------
# Compatibility wrappers
# ---------------------------------------------------------------------------


def render_class_performance_bar(class_summary: pd.DataFrame) -> None:
    """Render the average performance by unidade."""
    render_unidade_performance_bar(class_summary)


def render_class_performance_box(df_filtrado: pd.DataFrame) -> None:
    """Compatibility wrapper that renders turma distribution."""
    render_turma_performance_box(df_filtrado)
