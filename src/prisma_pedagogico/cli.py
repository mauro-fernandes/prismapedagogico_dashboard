import os
import sys


def main() -> None:
    """Executa o dashboard Streamlit como comando de terminal do pacote."""
    from streamlit.web import cli as stcli

    script_path = os.path.join(os.path.dirname(__file__), "app.py")

    args = ["streamlit", "run", script_path]
    if "AUTO_RERUN_SL" in os.environ:
        args.append("--server.runOnSave=true")

    sys.argv = args
    raise SystemExit(stcli.main())

