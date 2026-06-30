"""Public package API for Prisma Pedagógico.

Keep imports lazy to avoid side effects during Streamlit page module loading.
"""

from __future__ import annotations


def render_app() -> None:
    """Run the Streamlit app entrypoint.

    Imported lazily to avoid circular/re-entrant imports when page modules import
    package submodules in production environments.
    """
    from .app import render_app as _render_app

    _render_app()


__all__ = ["render_app"]
