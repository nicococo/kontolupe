import pandas as pd

from kontolupe.suggest import suggestions

SPENDING = ["Groceries", "Eating out", "Health", "Leisure", "Uncategorised"]


def payments(*rows):
    """(merchant, category, amount[, counterparty]) per payment; merchant_key is the merchant."""
    data = pd.DataFrame([(r[0], r[1], r[2], r[3] if len(r) > 3 else r[0]) for r in rows],
                        columns=["merchant", "category", "amount", "counterparty"])
    return data.assign(merchant_key=data["merchant"], purpose="", kind="spending", edited=False)


def test_merchants_that_look_alike_are_merged_under_the_plainest_name():
    data = payments(*[("Lidl", "Groceries", -20.0)] * 5, ("Lidl sagt Danke", "Groceries", -12.0),
                    ("LIDL 4711", "Groceries", -9.0), ("Bäckerei Wagner", "Groceries", -3.0),
                    ("Bäckerei Huber", "Groceries", -4.0))
    merges = [s for s in suggestions(data, "Uncategorised", SPENDING, set(), {}) if s.kind == "merge"]
    assert len(merges) == 1  # two bakeries sharing a word aren't the same shop
    assert merges[0].target == "Lidl" and set(merges[0].keys) == {"Lidl sagt Danke", "LIDL 4711"}


def test_a_category_is_learned_from_other_merchants_sharing_a_word():
    data = payments(("Edeka Huber", "Groceries", -30.0), ("Edeka Center", "Groceries", -40.0),
                    ("Edeka Südbayern", "Uncategorised", -25.0), ("Kiosk Geretsried", "Uncategorised", -5.0),
                    *[(f"Shop {i} Geretsried", "Groceries", -5.0) for i in range(8)])
    found = {s.names[0]: s for s in suggestions(data, "Uncategorised", SPENDING, set(), {}) if s.kind == "category"}
    assert found["Edeka Südbayern"].target == "Groceries"
    assert set(found["Edeka Südbayern"].because) == {"Edeka Huber", "Edeka Center"}
    assert "Kiosk Geretsried" not in found  # a town in many names is no hint


def test_a_merchant_split_across_categories_and_what_you_turned_down():
    data = payments(*[("dm", "Groceries", -10.0)] * 4, ("dm", "Health", -15.0))
    split = suggestions(data, "Uncategorised", SPENDING, set(), {})
    assert [(s.kind, s.target, s.payments) for s in split] == [("consistent", "Groceries", 1)]
    assert suggestions(data, "Uncategorised", SPENDING, {split[0].id}, {}) == []
    assert suggestions(data, "Uncategorised", SPENDING, set(), {"dm": {"category": "Health"}}) == []


def test_the_merged_name_drops_codes_and_dots():
    data = payments(("Tierpark Be 1j1hYSbG30f", "Leisure", -12.0), ("Tierpark Be Uth9j4AtMG4", "Leisure", -12.0),
                    ("Schmidbaeck.Dietramsze", "Groceries", -3.0), ("Schmidbaeck Dietramsze", "Groceries", -3.0))
    targets = {s.target for s in suggestions(data, "Uncategorised", SPENDING, set(), {}) if s.kind == "merge"}
    assert targets == {"Tierpark Be", "Schmidbaeck Dietramsze"}


def test_a_town_in_the_names_of_unsorted_merchants_is_no_hint_either():
    # "Toelz" is in two sorted names, but also in four unsorted ones of every kind: it's the town
    data = payments(("Lidl Bad Toelz", "Groceries", -20.0), ("Maerz Toelz", "Groceries", -15.0),
                    *[(f"{shop} Toelz", "Uncategorised", -9.0) for shop in ("Sparkasse", "Bowling", "Kletterzentrum", "Spielzeit")])
    assert [s for s in suggestions(data, "Uncategorised", SPENDING, set(), {}) if s.kind == "category"] == []
