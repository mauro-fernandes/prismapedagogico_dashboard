"""Tests for chart rendering helpers in components/charts.py.

These tests verify that chart functions handle common inputs — including empty
DataFrames and optional columns — without raising exceptions.  Since Streamlit
rendering cannot run outside a Streamlit session, the tests mock ``st`` calls
and inspect only the Plotly figures produced.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from prisma_pedagogico.components.charts import render_descriptor_performance_bar


def _patch_st():
    """Context manager that replaces streamlit calls with no-ops."""
    return patch("prisma_pedagogico.components.charts.st", new_callable=MagicMock)


# ---------------------------------------------------------------------------
# render_descriptor_performance_bar
# ---------------------------------------------------------------------------


def test_render_descriptor_performance_bar_empty_shows_info():
    """Empty DataFrame must show an info message, not raise."""
    with _patch_st() as mock_st:
        render_descriptor_performance_bar(pd.DataFrame())
        mock_st.info.assert_called_once()
        mock_st.plotly_chart.assert_not_called()


def test_render_descriptor_performance_bar_renders_chart():
    """Valid descriptor summary must call plotly_chart once."""
    df = pd.DataFrame(
        {
            "descritor": ["Localização de informação", "Inferência de sentido"],
            "media_acerto": [30.0, 60.0],
            "num_questoes": [2, 1],
        }
    )
    with _patch_st() as mock_st:
        render_descriptor_performance_bar(df)
        mock_st.plotly_chart.assert_called_once()


def test_render_descriptor_performance_bar_with_optional_columns():
    """Optional pior_questao column must not cause an error."""
    df = pd.DataFrame(
        {
            "descritor": ["Descritor A", "Descritor B"],
            "media_acerto": [20.0, 50.0],
            "num_questoes": [1, 2],
            "total_respostas": [10, 20],
            "pior_questao": [3, 1],
        }
    )
    with _patch_st() as mock_st:
        render_descriptor_performance_bar(df)
        mock_st.plotly_chart.assert_called_once()


def test_render_descriptor_performance_bar_single_row():
    """Single-row summary must render without error."""
    df = pd.DataFrame(
        {
            "descritor": ["Único Descritor"],
            "media_acerto": [45.0],
            "num_questoes": [1],
        }
    )
    with _patch_st() as mock_st:
        render_descriptor_performance_bar(df)
        mock_st.plotly_chart.assert_called_once()
