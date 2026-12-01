"""The whole app, run headless: every page in English and German, with two demo accounts, and no error."""

from datetime import date

import pytest
from streamlit.testing.v1 import AppTest

from kontolupe import analysis as A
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

    # every tab of the fixed costs, and leaving one payment out of them
    open_page(at, "fixed-costs")
    labels = [tab.label for tab in at.tabs]
    for label in labels:
        at.session_state["fixed_tab"] = label
        at.run()
        assert not at.exception, (label, at.exception)
        assert at.get("plotly_chart") or label == labels[-1], label  # every tab but the income list draws a chart
    at.session_state["fixed_tab"] = labels[0]
    at.run()
    i18n.set_language(lang)  # the ids are made from category names in the page's language
    biggest = max(A.recurring(at.session_state["loaded"][0], date.today()), key=lambda r: r.yearly_cost)
    leave_out = f"{biggest.key}|{i18n.stored(biggest.category)}"
    i18n.set_language("en")
    at.multiselect(key="not_fixed_0").set_value([leave_out]).run()
    assert not at.exception
    assert at.session_state["edits"].not_fixed == [leave_out]

    # adding a fixed cost from your payments: the form fills in the rest
    before = len(at.session_state["edits"].fixed)
    next(b for b in at.button if (b.key or "").startswith("FormSubmitter:add_fixed")).click().run()
    assert not at.exception, at.exception
    assert len(at.session_state["edits"].fixed) == before + 1
    assert not i18n.MISSING


@pytest.mark.parametrize("lang, words", [("en", "public online demo"), ("de", "öffentliche Online-Demo")])
def test_online_import_page_says_where_it_runs(lang, words, monkeypatch):
    monkeypatch.delenv("KONTOLUPE_DATA", raising=False)
    at = AppTest.from_file(APP, default_timeout=120)
    at.query_params["lang"] = lang
    at.run()  # without data, the app opens on the Import page
    shown = " ".join(str(h.proto.body) for h in at.get("html"))
    assert words in shown and "uvx kontolupe" in shown and "FAQ" in shown
