"""The whole app, run headless: every page in English and German, with two demo accounts, and no error."""

import pytest
from streamlit.testing.v1 import AppTest

from kontolupe import i18n

APP = str(__import__("pathlib").Path(__file__).parents[1] / "src/kontolupe/app.py")
PAGES = ["", "spending", "fixed-costs", "long-view", "fire", "anomalies", "transactions", "import"]


def open_page(at: AppTest, url_path: str) -> None:
    # pages are functions, not files, so AppTest.switch_page can't reach them; pick them by their registration
    at._page_hash = next(k for k, v in at._registered_pages.items() if v.get("url_pathname") == url_path)
    at.run()


@pytest.mark.parametrize("lang", ["en", "de"])
def test_every_page_runs(lang, monkeypatch):
    monkeypatch.delenv("KONTOLUPE_DATA", raising=False)  # no folder: the online version, nothing touches disk
    i18n.MISSING.clear()
    at = AppTest.from_file(APP, default_timeout=120)
    at.query_params["lang"] = lang
    at.run()
    at.button(key="import_demo").click().run()
    at.button(key="side_demo").click().run()
    assert not at.exception
    assert at.session_state["language"] == lang  # kept through the switch to the overview
    for page in PAGES:
        open_page(at, page)
        assert not at.exception, (page, at.exception)
    assert len(at.multiselect[0].options) == 2
    assert not i18n.MISSING
