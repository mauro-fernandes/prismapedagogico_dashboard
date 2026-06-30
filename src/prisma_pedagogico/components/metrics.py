"""Metric card rendering helpers."""

from __future__ import annotations

from typing import Mapping

import streamlit as st


def render_metric_cards(metricas: Mapping[str, float | int]) -> None:
    """Render the four headline KPI cards for the dashboard."""

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total de Alunos", metricas["total_alunos"])
    with col2:
        st.metric("Média Global", f"{metricas['media_global']:.1f}%")
    with col3:
        st.metric(
            "Média Português",
            f"{metricas['media_portugues']:.1f}%",
            delta=f"{(metricas['media_portugues'] - 50):.1f}% da meta",
            delta_color="normal",
        )
    with col4:
        st.metric(
            "Média Matemática",
            f"{metricas['media_matematica']:.1f}%",
            delta=f"{(metricas['media_matematica'] - 50):.1f}% da meta",
            delta_color="inverse",
        )


def render_response_metric_cards(metricas: Mapping[str, float | int]) -> None:
    """Render headline KPI cards for already-corrected student responses."""

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total de Alunos", metricas["total_alunos"])
    with col2:
        st.metric("Média de Acertos", f"{metricas['media_acertos']:.1f}%")
    with col3:
        st.metric("Mediana de Acertos", f"{metricas['mediana_acertos']:.1f}%")
    with col4:
        st.metric(
            "Média de Questões Certas", f"{metricas['media_questoes_certas']:.1f}"
        )
