"""Suggestions for tidying merchants and categories, learned from the payments you've already sorted.

Three kinds, each one click to apply or to turn down:

- category: a merchant without a category, and the category of the payments that share its words
- merge:    merchants that look like the same one ("Lidl sagt Danke", "Lidl"), to be shown under one name
- consistent: a merchant whose payments ended up in several categories, to be put in its main one
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher

import pandas as pd

from .categorize import LEGAL_FORMS

# words that say nothing about what was bought: payment jargon, legal forms, places, filler
NOISE = set("""
visa mastercard debitkartenumsatz kartenzahlung karte lastschrift basislastschrift folgelastschrift sepa
ueberweisung überweisung gutschrift dauerauftrag echtzeitüberweisung einzug abbuchung zahlung umsatz kaufumsatz
vom bei und der die das den dem des fuer für mit von auf aus nach zum zur eur euro ihre ihr ihren danke sagt
gmbh mbh kgaa ohg gbr ltd inc corp sarl markt filiale store shop online deutschland germany berlin muenchen
münchen hamburg koeln köln frankfurt stuttgart leipzig dresden nuernberg nürnberg bremen hannover duesseldorf
düsseldorf rechnung kundennummer kunde referenz mandat mandatsreferenz glaeubiger gläubiger end ref nr nummer
datum betrag order bestellung paypal europe s.a.r.l amzn mktp payments
sumup zettle izettle square klarna stripe adyen nexi payone sofort giropay wero
""".split())
# first words shared by unrelated shops, so they don't make two merchants the same one
GENERIC = set("""
bäckerei baeckerei apotheke praxis cafe café restaurant pizzeria hotel stadt stadtwerke tankstelle kiosk
metzgerei autohaus hausverwaltung fitnessstudio kita schule gemeinde landeshauptstadt finanzamt dr zahnarzt
optik buchhandlung blumen friseur salon physiotherapie tierarzt deutsche bank sparkasse volksbank
""".split())


@dataclass(frozen=True)
class Suggestion:
    id: str                  # stable, so a suggestion you turned down stays down
    kind: str                # "category", "merge", "consistent"
    keys: tuple[str, ...]    # the merchants it changes (merchant_key)
    target: str              # the category, or the name to merge under
    names: tuple[str, ...]   # the merchants as shown
    payments: int
    amount: float            # euros involved, for ordering
    because: tuple[str, ...] = ()  # for a category: the merchants it was learned from


def words(text: str) -> set[str]:
    """The telling words of a merchant or booking text: letters only, four or more, no jargon."""
    return {w for w in re.findall(r"[a-zäöüß]{4,}", text.lower()) if w not in NOISE}


def suggestions(data: pd.DataFrame, uncategorised: str, spending: list[str], ignored: set[str],
                merchants: dict[str, dict]) -> list[Suggestion]:
    """Everything worth suggesting, most euros first; `merchants` are your merchant edits, which are respected."""
    found = _categories(data, uncategorised, spending) + _merges(data) + _consistent(data, uncategorised, merchants)
    return sorted((s for s in found if s.id not in ignored), key=lambda s: -s.amount)


def _categories(data: pd.DataFrame, uncategorised: str, spending: list[str]) -> list[Suggestion]:
    spend = data[(data["kind"] == "spending") & (data["amount"] < 0)]
    # the names only: booking texts are full of places, dates and card jargon that say nothing about the shop
    text = spend["merchant"] + " " + spend["counterparty"]
    # which categories each word appears in, counted per merchant so one big merchant can't outvote the rest
    votes: dict[str, Counter] = defaultdict(Counter)
    seen: dict[tuple[str, str], set[str]] = defaultdict(set)  # (word, category) -> the merchants it came from
    done = spend[spend["category"] != uncategorised]
    for (_, cat), group in done.groupby(["merchant_key", "category"]):
        for w in set().union(*(words(line) for line in text[group.index])):
            votes[w][cat] += 1
            seen[(w, cat)].add(group["merchant"].iloc[0])
    # a word in the names of many merchants, sorted or not, is a town or a chain of everything, not a hint
    spread = Counter(w for _, group in spend.groupby("merchant_key")
                     for w in set().union(*(words(line) for line in text[group.index])))
    votes = {w: c for w, c in votes.items() if spread[w] <= 5}
    out = []
    for key, group in spend[spend["category"] == uncategorised].groupby("merchant_key"):
        tally: Counter = Counter()
        for w in set().union(*(words(line) for line in text[group.index])):
            tally.update(votes.get(w, {}))
        if not tally:
            continue
        best, n = tally.most_common(1)[0]
        if n < 2 or n / sum(tally.values()) < 0.6 or best not in spending:
            continue
        name = group["merchant"].iloc[0]
        because = set().union(*(seen[(w, best)] for line in text[group.index] for w in words(line))) - {name}
        out.append(Suggestion(f"category:{key}:{best}", "category", (key,), best, (name,), len(group),
                              float(-group["amount"].sum()), tuple(sorted(because)[:3])))
    return out


def _core(name: str) -> str:
    """A merchant name without legal forms, numbers and punctuation, for comparing."""
    name = LEGAL_FORMS.sub("", name.lower())
    return re.sub(r"\s+", " ", re.sub(r"[^a-zäöüß ]+", " ", name)).strip()


def _merges(data: pd.DataFrame) -> list[Suggestion]:
    counted = data[data["kind"] != "excluded"]
    per = counted.groupby("merchant_key").agg(name=("merchant", "first"), n=("amount", "size"),
                                              total=("amount", lambda a: float(a.abs().sum())))
    groups: dict[str, list[str]] = defaultdict(list)
    for key, row in per.iterrows():
        core = _core(row["name"])
        first = core.split(" ")[0] if core else ""
        if len(first) >= 3 and first not in GENERIC and first not in NOISE:
            groups[first].append(key)
    out = []
    for first, keys in groups.items():
        names = {k: per.loc[k, "name"] for k in keys}
        if len(set(names.values())) < 2:
            continue  # already one name
        # keep to the ones that really look alike: one name starts with the other, or they're close
        anchor = max(keys, key=lambda k: (per.loc[k, "n"], -len(names[k])))
        alike = [k for k in keys if k == anchor or _alike(_core(names[k]), _core(names[anchor]))]
        if len({names[k] for k in alike}) < 2:
            continue
        target = _plainest([names[k] for k in alike], {names[k]: per.loc[k, "n"] for k in alike})
        moving = tuple(sorted(k for k in alike if names[k] != target))
        out.append(Suggestion(f"merge:{'|'.join(sorted(alike))}", "merge", moving, target,
                              tuple(sorted({names[k] for k in alike})), int(per.loc[alike, "n"].sum()),
                              float(per.loc[alike, "total"].sum())))
    return out


def _plainest(candidates: list[str], uses: dict[str, int]) -> str:
    """The name to show: shortest without numbers and legal forms, then fewest dots and dashes, then the most used.
    When even that one ends in a code ("Tierpark Be 1j1hYSbG30f"), the words all the names start with."""
    best = min(candidates, key=lambda n: (len(_core(n)), len(re.findall(r"[^\w\s]", n)), len(n), -uses[n]))
    if any(ch.isdigit() for ch in best):
        common = []
        for words_ in zip(*(n.split() for n in candidates)):
            if len(set(words_)) > 1:
                break
            common.append(words_[0])
        if common and len(" ".join(common)) >= 4:
            return " ".join(common)
    return best


def _alike(a: str, b: str) -> bool:
    return a.startswith(b) or b.startswith(a) or SequenceMatcher(None, a, b).ratio() >= 0.6


def _consistent(data: pd.DataFrame, uncategorised: str, merchants: dict[str, dict]) -> list[Suggestion]:
    spend = data[(data["kind"] == "spending") & (data["amount"] < 0)]
    if "edited" in spend:
        spend = spend[~spend["edited"]]  # a payment you sorted yourself is where you want it
    out = []
    for key, group in spend.groupby("merchant_key"):
        if "category" in merchants.get(key, {}):
            continue  # you set this merchant's category yourself
        counts = group["category"].value_counts()
        if len(counts) < 2 or len(group) < 4:
            continue
        main = counts.index[0]
        if main == uncategorised or counts.iloc[0] / len(group) < 0.6:
            continue
        others = group[group["category"] != main]
        out.append(Suggestion(f"consistent:{key}:{main}", "consistent", (key,), main, (group["merchant"].iloc[0],),
                              len(others), float(-others["amount"].sum()),
                              tuple(f"{c}: {n}" for c, n in counts.iloc[1:].items())))
    return out
