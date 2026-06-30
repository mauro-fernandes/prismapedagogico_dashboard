from prisma_pedagogico.core.data_loader import (
    discover_csv_files,
    persist_uploaded_files,
)


class _FakeUploadedFile:
    def __init__(self, name: str, content: bytes) -> None:
        self.name = name
        self._content = content

    def getbuffer(self) -> memoryview:
        return memoryview(self._content)


def test_persist_uploaded_files_writes_csvs(tmp_path):
    saved_paths = persist_uploaded_files(
        [_FakeUploadedFile("dados.csv", b"coluna\n1\n")],
        tmp_path / "uploads",
    )

    assert saved_paths[0].read_text(encoding="utf-8") == "coluna\n1\n"


def test_discover_csv_files_returns_sorted_paths(tmp_path):
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    (uploads_dir / "b.csv").write_text("x\n1\n", encoding="utf-8")
    (uploads_dir / "a.csv").write_text("x\n1\n", encoding="utf-8")

    discovered = discover_csv_files(uploads_dir)

    assert [path.name for path in discovered] == ["a.csv", "b.csv"]


def test_discover_csv_files_returns_empty_when_dir_missing(tmp_path):
    result = discover_csv_files(tmp_path / "nonexistent")

    assert result == ()
