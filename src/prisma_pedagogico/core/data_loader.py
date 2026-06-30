"""Generic file I/O helpers for the dashboard.

This module provides format-agnostic utilities for persisting uploaded CSV
files and discovering files in upload directories. It has no knowledge of any
specific data schema or ingestion format.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class UploadedCSVLike(Protocol):
    """Minimal protocol for uploaded CSV files coming from Streamlit."""

    name: str

    def getbuffer(self) -> memoryview: ...


def discover_csv_files(upload_dir: str | Path) -> tuple[Path, ...]:
    """Return CSV files discovered in the given upload directory."""

    upload_path = Path(upload_dir)
    if not upload_path.exists():
        return ()

    return tuple(
        sorted(
            (path for path in upload_path.glob("*.csv") if path.is_file()),
            key=lambda path: path.name.lower(),
        )
    )


def persist_uploaded_files(
    uploaded_files: Sequence[UploadedCSVLike],
    upload_dir: str | Path,
) -> tuple[Path, ...]:
    """Persist uploaded CSV files into the given upload directory."""

    upload_path = Path(upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)

    saved_paths: list[Path] = []
    for uploaded_file in uploaded_files:
        target_path = upload_path / Path(uploaded_file.name).name
        target_path.write_bytes(uploaded_file.getbuffer())
        saved_paths.append(target_path)

    return tuple(saved_paths)
