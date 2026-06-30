import pandas as pd

from prisma_pedagogico.core.schema_probe import probe_csv_directory, probe_csv_schema


def test_probe_csv_schema_returns_columns_and_dtypes(tmp_path):
    csv_path = tmp_path / "sample.csv"
    pd.DataFrame(
        {
            "segment": ["2 Seg", "3 Seg"],
            "class": ["A", "B"],
            "n_students": [10, 11],
        }
    ).to_csv(csv_path, index=False)

    result = probe_csv_schema(csv_path)

    assert result.row_count == 2
    assert result.columns == ("segment", "class", "n_students")
    assert result.dtypes["n_students"] in {"int64", "int32"}


def test_probe_csv_directory_returns_sorted_results(tmp_path):
    pd.DataFrame({"x": [1]}).to_csv(tmp_path / "b.csv", index=False)
    pd.DataFrame({"x": [1]}).to_csv(tmp_path / "a.csv", index=False)

    results = probe_csv_directory(tmp_path)

    assert [result.file_path.name for result in results] == ["a.csv", "b.csv"]
