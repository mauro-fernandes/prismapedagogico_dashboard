"""Schema probing utilities for external CSV discovery.

These functions inspect external platform exports without changing runtime
ingestion, helping build mapping rules incrementally.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class CsvProbeResult:
    """Summary of a single CSV file structure."""

    file_path: Path
    row_count: int
    columns: tuple[str, ...]
    dtypes: dict[str, str]


def probe_csv_schema(csv_path: str | Path) -> CsvProbeResult:
    """Inspect one CSV and return basic structural metadata."""

    path = Path(csv_path)
    df = pd.read_csv(path)
    return CsvProbeResult(
        file_path=path,
        row_count=len(df),
        columns=tuple(df.columns.astype(str).tolist()),
        dtypes={column: str(dtype) for column, dtype in df.dtypes.items()},
    )


def probe_csv_directory(directory_path: str | Path) -> tuple[CsvProbeResult, ...]:
    """Inspect all CSV files inside a directory in alphabetical order."""

    path = Path(directory_path)
    csv_files = sorted(
        (csv_file for csv_file in path.glob("*.csv") if csv_file.is_file()),
        key=lambda csv_file: csv_file.name.lower(),
    )
    return tuple(probe_csv_schema(csv_file) for csv_file in csv_files)
