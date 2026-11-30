"""The `kontolupe` command: which arguments reach Streamlit and which reach the app."""

import sys
from pathlib import Path

import pytest

from kontolupe import cli


def started(monkeypatch, *args: str) -> list[str]:
    """Run the command without starting Streamlit; return the arguments it would have started it with."""
    seen = []
    monkeypatch.setattr("streamlit.web.cli.main", lambda: seen.append(list(sys.argv)) or 0)
    monkeypatch.setattr(sys, "argv", ["kontolupe", *args])
    with pytest.raises(SystemExit):
        cli.main()
    return seen[0]


def test_data_folder_and_port(monkeypatch, tmp_path: Path):
    argv = started(monkeypatch, "--data", str(tmp_path), "--port", "8600")
    assert argv[:2] == ["streamlit", "run"] and argv[2].endswith("app.py")
    assert argv[3:] == ["--server.port", "8600", "--", "--data", str(tmp_path.resolve())]


def test_without_a_folder_it_still_names_one(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("KONTOLUPE_DATA", raising=False)
    monkeypatch.chdir(tmp_path)  # so the app never runs in its in-memory online mode by accident
    assert started(monkeypatch)[-2:] == ["--data", str((tmp_path / "data").resolve())]


def test_lan_listens_everywhere_but_shows_the_network_address(monkeypatch, tmp_path: Path):
    monkeypatch.setattr("streamlit.net_util.get_internal_ip", lambda: "192.168.1.20")
    argv = started(monkeypatch, "--lan", "--data", str(tmp_path))
    assert argv[3:7] == ["--server.address", "0.0.0.0", "--browser.serverAddress", "192.168.1.20"]


def test_demo_writes_made_up_exports_to_a_fresh_folder(monkeypatch):
    argv = started(monkeypatch, "--demo")
    folder = Path(argv[argv.index("--data") + 1])
    assert len(list(folder.glob("demo-*.csv"))) == 2
