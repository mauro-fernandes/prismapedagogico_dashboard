"""Prisma Pedagógico — main Streamlit entrypoint.

This module sets up the multi-page navigation.  Shared utility functions
live in ``shared.py`` to avoid circular imports with page modules.
"""

from __future__ import annotations
from pathlib import Path

import streamlit as st

_FAVICON_PATH = Path(__file__).parent / "assets" / "favicon_ced01.png"


@st.cache_data
def _load_page_icon(path: str) -> bytes:
    """Load favicon bytes once per process to reduce media churn on reruns."""
    return Path(path).read_bytes()


def render_app() -> None:
    st.set_page_config(
        page_title="Painel Avaliações Diagnósticas - CED 01 Brasília",
        page_icon=_load_page_icon(str(_FAVICON_PATH)),
        layout="wide",
        initial_sidebar_state="auto",
    )

    pages_dir = Path(__file__).parent / "pages"

    turma_page = st.Page(
        str(pages_dir / "turma.py"),
        title="Turma",
        icon="\U0001f4ca",
        default=True,
    )
    aluno_page = st.Page(
        str(pages_dir / "aluno.py"),
        title="Aluno",
        icon="\U0001f464",
    )
    batch_page = st.Page(
        str(pages_dir / "batch.py"),
        title="Lote",
        icon="📦",
    )

    page = st.navigation([turma_page, aluno_page, batch_page])
    page.run()

    st.sidebar.info(
        "Arquivos já trazem o acerto por questão. O módulo de cálculo de score permanece desativado por padrão."
    )
    st.markdown("<br>" * 3, unsafe_allow_html=True)
    st.divider()
    st.caption(
        "Desenvolvido e idealizado em 2026 com ❤️ pela Supervisão, Coordenação Pedagógica e Professores, com apoio da equipe gestora do CED 01 de Brasília."
    )
    st.divider()
    st.caption("Símbolo da Logo adaptado do design original de João Júnior.")
    st.caption(
        "Código-fonte disponível em [GitHub](https://github.com/mauro-fernandes/prisma-pedagogico)."
    )


if __name__ == "__main__":
    render_app()
