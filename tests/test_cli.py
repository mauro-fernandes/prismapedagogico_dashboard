import os
import sys

import prisma_pedagogico.cli as cli


def test_cli_main_calls_streamlit(monkeypatch):
    called = {}

    def fake_stcli_main():
        called["argv"] = list(sys.argv)
        return 0

    monkeypatch.setattr("streamlit.web.cli.main", fake_stcli_main)

    with monkeypatch.context() as m:
        m.delenv("AUTO_RERUN_SL", raising=False)
        m.setattr(sys, "argv", ["pytest"])
        try:
            cli.main()
        except SystemExit as exc:
            assert exc.code == 0

    assert called["argv"][0:2] == ["streamlit", "run"]
    assert os.path.basename(called["argv"][2]) == "app.py"
    assert "--server.runOnSave=true" not in called["argv"]


def test_cli_main_enables_run_on_save_when_key_exists(monkeypatch):
    called = {}

    def fake_stcli_main():
        called["argv"] = list(sys.argv)
        return 0

    monkeypatch.setattr("streamlit.web.cli.main", fake_stcli_main)

    with monkeypatch.context() as m:
        m.setenv("AUTO_RERUN_SL", "1")
        m.setattr(sys, "argv", ["pytest"])
        try:
            cli.main()
        except SystemExit as exc:
            assert exc.code == 0

    assert "--server.runOnSave=true" in called["argv"]


def test_cli_main_enables_run_on_save_with_empty_key_value(monkeypatch):
    called = {}

    def fake_stcli_main():
        called["argv"] = list(sys.argv)
        return 0

    monkeypatch.setattr("streamlit.web.cli.main", fake_stcli_main)

    with monkeypatch.context() as m:
        m.setenv("AUTO_RERUN_SL", "")
        m.setattr(sys, "argv", ["pytest"])
        try:
            cli.main()
        except SystemExit as exc:
            assert exc.code == 0

    assert "--server.runOnSave=true" in called["argv"]
