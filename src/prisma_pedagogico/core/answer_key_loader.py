"""Loader for answer-key CSV exports from external platforms.

Answer keys are organized by EJA segment (2º or 3º) following a strict naming convention:
  quiz-{YYYY.S} - {N} Segmento-AllAnswerKeys.csv

  where {N} ∈ {2, 3} determines the segment folder.

Each answer key is enriched with:
  - segmento: extracted from filename pattern
  - disciplina: auto-detected from tags ("Português" or "Matemática")
  - tags: normalized list from Tags column
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
import json
from pathlib import Path
import re

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ANSWER_KEY_SCHEMA_PATH = (
    PROJECT_ROOT / "data" / "anchors" / "answer_key_schema.json"
)
DEFAULT_ANSWER_KEYS_ROOT = PROJECT_ROOT / "data" / "samples" / "answer_keys"
VALID_SEGMENTS = ("2", "3")


def _extract_segment_from_filename(filename: str) -> str | None:
    """Extract EJA segment from filename pattern: quiz-{YYYY.S} - {N} Segmento-{*}.csv

    Returns:
        "2" or "3" if pattern matches, None otherwise.
    """
    match = re.search(r"-\s*([23])\s+[Ss]egmento", filename)
    if match:
        return match.group(1)
    return None


def _extract_quiz_version_from_filename(filename: str) -> str | None:
    """Extract quiz version (YYYY.S) from filename: quiz-{YYYY.S} - {N} Segmento-{*}.csv

    Returns:
        Version string such as "2026.1" or "2025.2" if pattern matches, None otherwise.
    """
    match = re.search(r"quiz-(\d{4}\.\d+)", filename)
    return match.group(1) if match else None


_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "question_number": ("Question Number", "question number", "numero_questao"),
    "key_letter": ("Key Letter", "key letter", "gabarito", "resposta_correta"),
    "response_mapping": ("Response/Mapping", "response/mapping", "response mapping"),
    "point_value": ("Point Value", "point value", "pontuacao"),
    "tags": ("Tags", "tags"),
}


@dataclass(frozen=True)
class AnswerKeyValidationResult:
    """Validation status for normalized answer-key data."""

    is_valid: bool
    missing_required_columns: tuple[str, ...]
    rows_missing_disciplina: tuple[int, ...] = ()
    rows_missing_descritor: tuple[int, ...] = ()


@dataclass(frozen=True)
class AnswerKeyLoadResult:
    """Normalized answer-key data and validation metadata."""

    dataframe: pd.DataFrame
    validation: AnswerKeyValidationResult
    source_filename: str = ""
    quiz_version: str | None = None


def _detect_delimiter(first_line: str) -> str:
    semicolon_count = first_line.count(";")
    comma_count = first_line.count(",")
    return ";" if semicolon_count > comma_count else ","


def _read_flexible_csv(csv_path: str | Path) -> pd.DataFrame:
    path = Path(csv_path)
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    if not lines:
        return pd.DataFrame()

    delimiter = _detect_delimiter(lines[0])
    reader = csv.reader(lines, delimiter=delimiter)
    rows = list(reader)
    if not rows:
        return pd.DataFrame()

    header = rows[0]
    expected_len = len(header)
    normalized_rows: list[list[str]] = []
    for row in rows[1:]:
        if len(row) < expected_len:
            row = row + [""] * (expected_len - len(row))
        elif len(row) > expected_len:
            row = row[: expected_len - 1] + [delimiter.join(row[expected_len - 1 :])]
        normalized_rows.append(row)

    return pd.DataFrame(normalized_rows, columns=[column.strip() for column in header])


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map: dict[str, str] = {}
    normalized_by_alias = {
        alias.casefold(): canonical
        for canonical, aliases in _COLUMN_ALIASES.items()
        for alias in aliases
    }
    for column in df.columns:
        canonical = normalized_by_alias.get(str(column).strip().casefold())
        if canonical:
            rename_map[column] = canonical
    return df.rename(columns=rename_map)


def _normalize_answer_key_values(
    df: pd.DataFrame, segmento: str | None = None
) -> pd.DataFrame:
    """Normalize and enrich answer-key columns.

    Args:
        df: Raw dataframe from CSV
        segmento: EJA segment ("2" or "3"), added to output

    Returns:
        Normalized dataframe with columns: [question_number, key_letter, point_value,
                                             tags, disciplina, segmento]
    """
    normalized = df.copy()

    if (
        "key_letter" not in normalized.columns
        and "response_mapping" in normalized.columns
    ):
        normalized["key_letter"] = normalized["response_mapping"]

    if "key_letter" in normalized.columns and "response_mapping" in normalized.columns:
        fallback_letters = normalized["response_mapping"].astype(str).str.strip()
        key_letter = normalized["key_letter"].astype(str).str.strip()
        normalized["key_letter"] = key_letter.mask(key_letter == "", fallback_letters)

    if "key_letter" in normalized.columns:
        normalized["key_letter"] = (
            normalized["key_letter"]
            .astype(str)
            .str.strip()
            .str.upper()
            .str.extract(r"([A-Z])", expand=False)
            .fillna("")
        )

    if "question_number" in normalized.columns:
        normalized["question_number"] = pd.to_numeric(
            normalized["question_number"], errors="coerce"
        ).astype("Int64")

    if "point_value" in normalized.columns:
        normalized["point_value"] = pd.to_numeric(
            normalized["point_value"], errors="coerce"
        )

    if "tags" in normalized.columns:
        tag_column_positions = _get_tag_source_positions(normalized.columns)
        normalized["tags"] = normalized.apply(
            lambda row: _merge_tag_columns(row, tag_column_positions), axis=1
        )
        normalized["disciplina"] = normalized["tags"].apply(_extract_disciplina)
    else:
        normalized["tags"] = [[] for _ in range(len(normalized))]
        normalized["disciplina"] = ""

    ordered_columns = [
        "question_number",
        "key_letter",
        "point_value",
        "tags",
        "disciplina",
        "segmento",
    ]
    for column in ordered_columns:
        if column not in normalized.columns:
            if column == "segmento":
                normalized[column] = segmento or ""
            else:
                normalized[column] = pd.NA

    return normalized[ordered_columns]


def _split_tags(raw_value: str) -> list[str]:
    if not raw_value or raw_value.strip() == "":
        return []
    parts = [part.strip() for part in re.split(r"[,;]", raw_value) if part.strip()]
    seen: set[str] = set()
    ordered_unique_parts: list[str] = []
    for part in parts:
        key = part.casefold()
        if key in seen:
            continue
        seen.add(key)
        ordered_unique_parts.append(part)
    return ordered_unique_parts


def _get_tag_source_positions(columns: pd.Index) -> list[int]:
    columns_list = list(columns)
    if "tags" not in columns_list:
        return []
    tags_index = columns_list.index("tags")
    return list(range(tags_index, len(columns_list)))


def _merge_tag_columns(row: pd.Series, tag_column_positions: list[int]) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for position in tag_column_positions:
        value = row.iloc[position]
        if pd.isna(value):
            continue
        for tag in _split_tags(str(value)):
            key = tag.casefold()
            if key in seen:
                continue
            seen.add(key)
            merged.append(tag)
    return merged


def _has_disciplina_tag(tags: list[str]) -> bool:
    return any(_extract_disciplina([tag]) != "" for tag in tags)


def _has_non_disciplina_tag(tags: list[str]) -> bool:
    return any(_extract_disciplina([tag]) == "" for tag in tags)


def _extract_disciplina(tags: list[str]) -> str:
    for tag in tags:
        lowered = tag.casefold()
        if "portugu" in lowered:
            return "Português"
        if "matem" in lowered:
            return "Matemática"
    return ""


def load_answer_key_schema(
    schema_path: str | Path = DEFAULT_ANSWER_KEY_SCHEMA_PATH,
) -> dict[str, list[str]]:
    """Load answer-key schema definition from anchors directory."""

    path = Path(schema_path)
    if not path.exists():
        return {
            "required_columns": ["question_number", "key_letter", "point_value"],
            "optional_columns": ["tags", "disciplina"],
        }

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_answer_key_schema(
    df: pd.DataFrame,
    schema: dict[str, list[str]],
) -> AnswerKeyValidationResult:
    """Validate normalized answer-key dataframe against required columns."""

    required_columns = tuple(schema.get("required_columns", []))
    missing_columns = tuple(
        column for column in required_columns if column not in df.columns
    )

    rows_missing_disciplina: list[int] = []
    rows_missing_descritor: list[int] = []
    if "tags" in df.columns:
        for row in df.itertuples(index=False):
            row_tags = getattr(row, "tags", [])
            tags = row_tags if isinstance(row_tags, list) else []

            question_number = getattr(row, "question_number", pd.NA)
            if pd.isna(question_number):
                continue
            row_id = int(question_number)

            if not _has_disciplina_tag(tags):
                rows_missing_disciplina.append(row_id)
            if not _has_non_disciplina_tag(tags):
                rows_missing_descritor.append(row_id)

    return AnswerKeyValidationResult(
        is_valid=not missing_columns,
        missing_required_columns=missing_columns,
        rows_missing_disciplina=tuple(rows_missing_disciplina),
        rows_missing_descritor=tuple(rows_missing_descritor),
    )


def load_answer_key(
    csv_path: str | Path,
    schema_path: str | Path = DEFAULT_ANSWER_KEY_SCHEMA_PATH,
    segmento: str | None = None,
) -> AnswerKeyLoadResult:
    """Load and normalize one answer-key CSV export.

    Args:
        csv_path: Path to the CSV file
        schema_path: Path to the anchor schema JSON
        segmento: Optional EJA segment override. If None, extracted from filename.

    Returns:
        AnswerKeyLoadResult with normalized dataframe, validation status,
        source_filename, and quiz_version extracted from the filename.

    Note:
        If segmento is not provided, it's automatically extracted from the filename
        using the pattern: quiz-{YYYY.S} - {N} Segmento-{*}.csv
    """
    csv_path_obj = Path(csv_path)
    source_filename = csv_path_obj.name
    quiz_version = _extract_quiz_version_from_filename(source_filename)

    # Extract segmento from filename if not provided
    if segmento is None:
        extracted = _extract_segment_from_filename(source_filename)
        if extracted and extracted in VALID_SEGMENTS:
            segmento = extracted

    raw_df = _read_flexible_csv(csv_path)
    normalized_df = _normalize_answer_key_values(
        _normalize_columns(raw_df), segmento=segmento
    )
    validation = validate_answer_key_schema(
        normalized_df, load_answer_key_schema(schema_path)
    )
    return AnswerKeyLoadResult(
        dataframe=normalized_df,
        validation=validation,
        source_filename=source_filename,
        quiz_version=quiz_version,
    )


def discover_answer_keys(
    root_path: str | Path = DEFAULT_ANSWER_KEYS_ROOT,
) -> dict[str, list[Path]]:
    """Discover answer-key CSV files organized by segment.

    Args:
        root_path: Root directory containing segment subdirectories (2_segmento, 3_segmento)

    Returns:
        Dictionary mapping segment → list of CSV file paths
        Example: {"2": [Path(...), ...], "3": [Path(...), ...]}
    """
    root = Path(root_path)
    discovery = {seg: [] for seg in VALID_SEGMENTS}

    for segment in VALID_SEGMENTS:
        segment_dir = root / f"{segment}_segmento"
        if segment_dir.is_dir():
            csv_files = sorted(segment_dir.glob("*.csv"))
            discovery[segment] = csv_files

    return discovery


def load_answer_keys_by_segment(
    root_path: str | Path = DEFAULT_ANSWER_KEYS_ROOT,
    schema_path: str | Path = DEFAULT_ANSWER_KEY_SCHEMA_PATH,
) -> dict[str, list[AnswerKeyLoadResult]]:
    """Load all discovered answer-key CSVs, organized by segment.

    Args:
        root_path: Root directory with segment subdirectories
        schema_path: Path to anchor schema

    Returns:
        Dictionary mapping segment → list of AnswerKeyLoadResult objects.

    Example:
        results = load_answer_keys_by_segment()
        # results = {
        #     "2": [AnswerKeyLoadResult(...), ...],
        #     "3": [AnswerKeyLoadResult(...), ...]
        # }
    """
    discovered = discover_answer_keys(root_path)
    loaded = {seg: [] for seg in VALID_SEGMENTS}

    for segment, csv_files in discovered.items():
        for csv_path in csv_files:
            try:
                result = load_answer_key(csv_path, schema_path, segmento=segment)
                loaded[segment].append(result)
            except Exception as e:
                print(f"Warning: Failed to load {csv_path.name}: {e}")

    return loaded
