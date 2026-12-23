"""One way in for the command line, the page and the MCP server: say a pāṭha, or check one."""
import os
import re
from difflib import SequenceMatcher
from functools import lru_cache

from .check import compare
from .exam import _split
from .exam import compare as rebuild
from .labels import LABEL, NOTES, WHOLE, describe, rule_texts, said_before
from .order import ITI, PATHAS, NotEstablished
from .recite import Part, Reciter
from .sandhi import samhita, share_of_eights
from .text import load, pada_words

WORDS, HALVES = 24, 4  # the Ṛgveda has at most 18 words and 3 parts; the metre search grows fast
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
    try:
        found = _hymn(path, id.rsplit(".", 1)[0]).get(id)
    except OSError:  # its own text would show the path
        raise Problem("The file that SHIKSHA_RV_CSV names cannot be read.") from None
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
    if len(halves) > HALVES or max(map(len, halves)) > WORDS:
        raise Problem(f"Give one mantra: at most {HALVES} half-verses of {WORDS} words, with ॥ after each half-verse.")
    return Reciter(halves), halves, "", {"from-pada"}, None


def _said(patha, mantra, pada, padas):
    if patha not in KINDS:
        raise Problem(f"Unknown pāṭha {patha!r}. Known: {', '.join(KINDS)}.")
    try:
        if padas and patha not in IN_PADAS:
            raise Problem(f"The number of words in each pāda is asked for only with {' and '.join(IN_PADAS)}.")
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
    stretches = [range(low + 1, low + len(h) + 1) for low, h in zip([0, *sorted(ends)], halves)]
    if patha in WHOLE:
        stretches = [range(1, n + 1)]
    for stretch in stretches:  # as in the corpus
        mine = [p for p in parts if p.numbers[0] in stretch or p.numbers == (ITI,)]
        r, k = describe(mine, patha, reciter, stretch, len(halves), ends, id)
        rules |= r
        more |= k
    if patha != "pada":
        more |= notes
        if patha != "samhita" and any((id, h) in said_before() for h in range(1, len(halves) + 1)):
            more.add("open:RV-SK-KRM-06")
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
        "label": "Copied from the padapāṭha given, not made by rules. Not checked by a reciter." if patha == "pada" else LABEL,
    }


def check(patha, text, mantra="", pada="", padas=()):
    """Where a pasted pāṭha differs from the engine's, word by word."""
    if len(text) > LIMIT:
        raise Problem("The text is too long.")
    text = re.sub(r"(?m)^[ \t]*#.*", "", text)  # such as the line that `say` puts first
    units, words, _, notes, target = _said(patha, mantra, pada, tuple(padas))
    against = "the padapāṭha" if patha == "pada" else "the engine's text"
    if patha == "samhita" and target:  # the source is the authority, not the engine
        units = [[_as_source(u[0], t)] for u, t in zip(units, target)]
        against = "the saṃhitā of the source text"
    try:
        report = compare(units, text)
    except ValueError as error:
        raise Problem(f"This text could not be checked: {error}.") from None
    findings = []
    for f in report.findings:
        part = units[f.unit - 1][f.part - 1]
        rules = f.rules
        if f.kind == "other-reading":
            rules = ("RV-SK-REV-06",)
        elif f.kind == "svara" and re.search("[१३]", f.expected + f.given):
            rules = ("RV-SK-SVR-06",)
        elif f.kind == "svara":  # rules about consonants and length say nothing about svara
            joins = tuple(r for r in rules if re.match("RV-SK-(VOW|REV|SVR|ITI)", r))
            rules = (*(joins or ("RV-SK-SVR-09",)), "RV-SK-SVR-02", "RV-SK-SVR-03")
            rules = tuple(dict.fromkeys(rules))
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
        "complete": whole,
        "label": ("The comparison is with text made by the cited rules, which no reciter has checked. "
                  "A difference may be the engine's fault." if against == "the engine's text" else f"Compared with {against}.")
                 + " Spaces, commas and ऽ are not checked.",
    }


def _as_source(part, text):
    """The engine's part with the letters of the source; each word begins at the letter that matches."""
    mine, theirs = ([u[0] for u in _split(t)] for t in (part.text, text))
    place = {}
    for _, a, b, c, d in SequenceMatcher(None, mine, theirs, False).get_opcodes():
        place.update({a + i: min(c + i, d) for i in range(b - a)})
    return part._replace(text=text, other="", starts=tuple(place.get(s, len(theirs)) for s in part.starts))
