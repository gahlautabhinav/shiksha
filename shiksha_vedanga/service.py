"""One way in for the command line, the page and the MCP server: say a pāṭha, or check one."""
import os
import re
from functools import lru_cache

from .check import compare
from .exam import compare as rebuild
from .labels import LABEL, NOTES, describe, rule_texts
from .order import PATHAS, NotEstablished
from .recite import Reciter
from .sandhi import samhita, share_of_eights
from .text import load, pada_words

LIMIT = 100_000  # characters; the longest pāṭha of one mantra has fewer
TWO_MANTRAS = "ratha-dvicakra-two-mantras"  # needs two mantras, so the tools leave it out
KINDS = [p for p in PATHAS if p not in (TWO_MANTRAS, "dhvaja-varga")]
IN_PADAS = {"ratha-tricakra": 3, "ratha-catushcakra": 4}


class Problem(ValueError):
    """Something the user can put right; its text is shown to them."""


@lru_cache(64)
def _hymn(path, hymn):
    mantras = list(load(path, hymn=hymn))
    eights = share_of_eights(m.pada for m in mantras) if mantras else None
    return {m.id: (m, eights) for m in mantras}


def _find(id):
    path = os.environ.get("SHIKSHA_RV_CSV")
    if not path:
        raise Problem("A mantra can be asked for by number only if SHIKSHA_RV_CSV gives the place of the text. "
                      "Give its padapāṭha instead.")
    if not re.fullmatch(r"([1-9]|10)\.\d{1,3}\.\d{1,3}", id):
        raise Problem(f"Give the mantra as maṇḍala.sūkta.mantra, such as 1.1.1, not {id!r}.")
    if not os.path.exists(path):
        raise Problem("The file that SHIKSHA_RV_CSV names does not exist.")
    found = _hymn(path, id.rsplit(".", 1)[0]).get(id)
    if not found:
        raise Problem(f"There is no mantra {id} in the text.")
    return found


@lru_cache(64)
def _source(mantra, pada):
    """(reciter, words of each half, id, notes about the text, saṃhitā halves)"""
    if bool(mantra) == bool(pada):
        raise Problem("Give either a mantra number or a padapāṭha.")
    if mantra:
        m, eights = _find(mantra)
        notes = {"source-corrected"} if any(i.startswith("corrected") for i in m.issues) else set()
        for words, target in zip(m.pada, m.samhita):
            if not rebuild(samhita(words, mantra=m.id, stanza=m.pada, eights=eights), target)[1]:
                notes.add("samhita-differs")
        return Reciter(m.pada, m.id, eights), m.pada, m.id, notes, m.samhita
    if len(pada) > LIMIT:
        raise Problem("The text is too long.")
    halves = [pada_words(h + " ॥")[0] for h in re.split("[॥\n]", pada) if re.search("[अ-ह]", h)]
    if not halves:
        raise Problem("The padapāṭha has no Devanagari words. Put । between words and ॥ after each half-verse.")
    return Reciter(halves), halves, "", set(), None


def _said(patha, mantra, pada, padas):
    if patha not in KINDS:
        raise Problem(f"Unknown pāṭha {patha!r}. Known: {', '.join(KINDS)}.")
    try:
        reciter, halves, id, notes, target = _source(mantra, pada)
        if patha in IN_PADAS and not padas:
            raise Problem(f"{patha} needs the number of words in each of its {IN_PADAS[patha]} pādas, such as 3,3,3.")
        units = reciter.say(patha, list(padas) if padas else None)
    except NotEstablished as error:
        raise Problem(f"Not established for the Ṛgveda: {error}.") from None
    except Problem:
        raise
    except (ValueError, KeyError, IndexError) as error:
        raise Problem(f"This text could not be read: {error}.") from None
    parts = [p for u in units for p in u]
    ends, n = set(), 0
    for h in halves:
        n += len(h)
        ends.add(n)
    rules, more = set(), set()
    for low, h in zip([0, *sorted(ends)], halves):  # half by half, as in the corpus
        stretch = range(low + 1, low + len(h) + 1)
        mine = [p for p in parts if p.numbers[0] in stretch]
        r, k = describe(mine, patha, reciter, stretch, len(halves), ends, id)
        rules |= r
        more |= k
    if patha != "pada":
        more |= notes
    elif "source-corrected" in notes:
        more.add("source-corrected")
    words = [w.raw for h in halves for w in h]
    return units, words, sorted(rules), sorted(more), target


def _numbers(p):
    return "=".join(map(str, p.numbers[::2])) if "iti" in p.numbers and len(p.numbers) > 1 else "-".join(map(str, p.numbers))


def _rules(ids):
    known = rule_texts()
    return [{"id": r, "rule": known.get(r, ("", ""))[0], "source": known.get(r, ("", ""))[1]} for r in ids]


def say(patha, mantra="", pada="", padas=()):
    """The text of a pāṭha, with its rules and what is not settled about it."""
    units, words, rules, notes, _ = _said(patha, mantra, pada, tuple(padas))
    return {
        "patha": patha,
        "mantra": mantra,
        "text": " ॥ ".join(" । ".join(p.text for p in u) for u in units) + " ॥",
        "units": [[{"words": _numbers(p), "text": p.text} for p in u] for u in units],
        "words": words,
        "rules": _rules(rules),
        "notes": [{"id": n, "note": NOTES[n]} for n in notes],
        "label": "Copied from the padapāṭha given." if patha == "pada" else LABEL,
    }


def check(patha, text, mantra="", pada="", padas=()):
    """Where a pasted pāṭha differs from the engine's, word by word."""
    if len(text) > LIMIT:
        raise Problem("The text is too long.")
    units, words, _, notes, target = _said(patha, mantra, pada, tuple(padas))
    try:
        report = compare(units, text)
    except ValueError as error:
        raise Problem(f"This text could not be checked: {error}.") from None
    against = "the engine's text"
    if patha == "samhita" and target and report.errors:  # the source is the authority, not the engine
        joined = [[u[0]._replace(text=t, other="")] for u, t in zip(units, target)]
        try:
            better = compare(joined, text)
        except AssertionError:
            better = None
        if better and len(better.errors) <= len(report.errors):
            report, against = better, "the saṃhitā of the source text"
    findings = []
    for f in report.findings:
        part = units[f.unit - 1][f.part - 1]
        rules = f.rules or (("RV-SK-SVR-02", "RV-SK-SVR-03") if f.kind in ("svara", "other-reading") else ())
        if f.kind == "other-reading":
            rules = ("RV-SK-REV-06",)
        findings.append({
            "kind": f.kind,
            "unit": f.unit,
            "step": _numbers(part),
            "words": [{"number": n, "word": words[n - 1]} for n in f.words],
            "expected": f.expected,
            "given": f.given,
            "expected_step": part.text,
            "at": f.at,
            "rules": _rules(rules),
        })
    errors = len(report.errors)
    whole = report.first == 0 and report.last == report.total - 1
    return {
        "patha": patha,
        "mantra": mantra,
        "agrees": not errors,
        "errors": errors,
        "compared_with": against,
        "covers": "all of it" if whole else f"steps {report.first + 1} to {report.last + 1} of {report.total}",
        "findings": findings,
        "text": report.text,
        "notes": [{"id": n, "note": NOTES[n]} for n in notes],
        "label": "The comparison is with text made by the cited rules, which no reciter has checked. "
                 "A difference may be the engine's fault.",
    }
