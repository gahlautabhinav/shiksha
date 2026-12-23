"""Checker: compare a pasted pāṭha with the engine's and name the wrong word and the rule.

The text is aligned by syllables. Spaces, commas and ऽ are not looked at. Steps are to be parted by
। or ॥ or a new line, since a final म् or न् is written otherwise at a pause. Three spellings
count as the same: ं for a final म् at a pause, ं for the matching nasal before a stop, and ँ or ं
before स्.
"""
from bisect import bisect_right
from difflib import SequenceMatcher
from typing import NamedTuple
import re

from .exam import CLASS, _split
from .order import ITI
from .sandhi import VOWELS
from .text import clean


class Finding(NamedTuple):
    kind: str  # letters, svara, missing, extra; other-reading is not an error (RV-SK-REV-06)
    unit: int  # counted from 1
    part: int  # inside the unit, from 1
    words: tuple  # word numbers
    expected: str
    given: str
    rules: tuple  # rules of the join where it stands; none if it is inside a word
    at: int  # where it stands in the cleaned text, in characters


class Report(NamedTuple):
    findings: list
    first: int  # the text given covers these parts, counted from 0 through all units
    last: int
    total: int
    text: str  # the text given, cleaned

    @property
    def errors(self):
        return [f for f in self.findings if f.kind != "other-reading"]


class _Letters:
    """Text as letters with svara, each with its place."""

    def __init__(self, text):
        self.text, self.at = text, []
        self.units = _split(text, self.at)
        for i, (u, following) in enumerate(zip(self.units, [*self.units[1:], ["", ""]])):
            if u[0] not in ("N", "Y", "R", "n", "m", "~"):
                continue
            if self._pause(i):
                if u[0] == "m":
                    u[0] = "M"
            elif CLASS.get(following[0]) == u[0] or u[0] in "m~" and following[0] in ("S", "z", "s", "h"):
                u[0] = "M"
        # syllables: consonants, a vowel, and M H ~ after it
        self.syllables, start = [], 0
        for i, u in enumerate(self.units):
            if u[0] in VOWELS:
                while i + 1 < len(self.units) and self.units[i + 1][0] in "MH~":
                    i += 1
                self.syllables.append((start, i + 1))
                start = i + 1
        if start < len(self.units):
            self.syllables.append((start, len(self.units)))
        self.keys = ["".join(u[0] for u in self.units[a:b]) for a, b in self.syllables]
        self.marks = [[u[1] for u in self.units[a:b]] for a, b in self.syllables]

    def _pause(self, i):
        end = self.at[i + 1] if i + 1 < len(self.at) else len(self.text)
        return end == len(self.text) or re.search("[।॥]", self.text[self.at[i] : end])

    def piece(self, lo, hi):
        """The text of units lo to hi."""
        if lo >= hi:
            return ""
        end = self.at[hi] if hi < len(self.at) else len(self.text)
        return self.text[self.at[lo] : end].strip(" ।॥ऽ")


def tidy(text):
    """The text given, without numbering, commas and dashes."""
    text = re.sub(r"\s*\n\s*|\s[–—-]+\s", " । ", text.strip())
    text = re.sub(r"(?<![^\s।॥|(])[०-९0-9.]+(?=[\s।॥|)]|$)", "", text)  # numbering; kampa digits touch a letter
    text = re.sub("[‐-―,;()\\-\u200b-\u200d\ufeff|]", lambda m: "।" if m[0] == "|" else "", text)
    text = re.sub("[ᳵᳶ]", "ः", text)
    return clean(text)[0]


def compare(units, text):
    """Compare the text with units as Reciter.say() gives them. Returns a Report."""
    parts = [(u, k, p) for u, unit in enumerate(units, 1) for k, p in enumerate(unit, 1)]
    want = _Letters(" । ".join(p.text for *_, p in parts))
    other = _Letters(" । ".join(p.other or p.text for *_, p in parts))
    have = _Letters(tidy(text))
    if not have.units:
        raise ValueError("no Devanagari text to check")
    begins, count = [], 0  # where each part begins, in units
    for *_, p in parts:
        begins.append(count)
        count += len(_split(p.text))
    assert count == len(want.units)

    steps = SequenceMatcher(None, want.keys, have.keys, False).get_opcodes()
    part_of = lambda unit: bisect_right(begins, unit) - 1
    first, last = 0, len(parts) - 1
    # whole parts missing at either end: the text covers only some of the pāṭha
    if steps and steps[0][0] == "delete" and len(steps) > 1:
        first = part_of(want.syllables[steps[0][2]][0])
        steps[0] = ("delete", _syllable(want, begins[first]), *steps[0][2:])
    if steps and steps[-1][0] == "delete" and len(steps) > 1:
        cut = want.syllables[steps[-1][1]][0]
        last = part_of(cut - 1)
        end = begins[last + 1] if last + 1 < len(begins) else len(want.units)
        steps[-1] = ("delete", steps[-1][1], _syllable(want, end), *steps[-1][3:])

    found = []

    def report(kind, a, b, c, d):
        """Syllables a to b of the wanted text against c to d of the given one."""
        lo = want.syllables[a][0] if a < len(want.syllables) else len(want.units)
        hi = want.syllables[b - 1][1] if b > a else lo
        x = have.syllables[c][0] if c < len(have.syllables) else len(have.units)
        y = have.syllables[d - 1][1] if d > c else x
        near = (lo, max(hi, lo + 1))
        if kind != "extra" and hi - lo == y - x:  # the very letters that differ
            bad = [i for i in range(hi - lo) if want.units[lo + i] != have.units[x + i]]
            near = (lo + bad[0], lo + bad[-1] + 1)
        n = min(part_of(min(near[0], len(want.units) - 1)), len(parts) - 1)
        u, k, p = parts[n]
        words, rules = _words(p, near[0] - begins[n], near[1] - begins[n])
        found.append(Finding(kind, u, k, words, want.piece(lo, hi), have.piece(x, y), rules, have.at[x] if x < len(have.at) else len(have.text)))

    for tag, a, b, c, d in steps:
        if tag == "equal":
            for i in range(b - a):
                if want.marks[a + i] != have.marks[c + i]:
                    choice = other.keys == want.keys and other.marks[a + i] == have.marks[c + i]
                    report("other-reading" if choice else "svara", a + i, a + i + 1, c + i, c + i + 1)
        elif tag == "replace" and b - a == d - c:
            i = 0
            while i < b - a:  # neighbours in one step are one fault
                j, n = i + 1, part_of(want.syllables[a + i][0])
                while j < b - a and part_of(want.syllables[a + j][0]) == n:
                    j += 1
                report("letters", a + i, a + j, c + i, c + j)
                i = j
        elif a < b or c < d:
            report({"replace": "letters", "delete": "missing", "insert": "extra"}[tag], a, b, c, d)
    return Report(found, first, last, len(parts), have.text)


def _syllable(letters, unit):
    """The number of the first syllable that begins at this unit or later."""
    return next((i for i, (a, _) in enumerate(letters.syllables) if a >= unit), len(letters.syllables))


def _words(part, lo, hi):
    """(word numbers, rules) of the units lo to hi of a part."""
    numbers = [n for n in part.numbers if n != ITI]
    if part.numbers == (ITI,):
        return (), ("RV-SK-ITI-10",)
    if ITI in part.numbers:
        return (numbers[0],), ("RV-SK-ITI-05",)
    starts = part.starts
    k = max(bisect_right(starts, max(lo, 0)) - 1, 0)
    words, rules = [], []
    for i in range(k, len(numbers)):
        if i > k and starts[i] >= hi:
            break
        words.append(numbers[i])
    for i in range(max(k, 1), len(starts)):  # a join counts if it is within one letter of the place
        if lo - 1 <= starts[i] <= hi:
            rules += part.rules[i - 1]
            if lo <= starts[i] < hi and {"RV-SK-VOW-01", "RV-SK-VOW-06"} & set(part.rules[i - 1]):
                words.insert(0, numbers[i - 1])  # one vowel made from two words
    return tuple(dict.fromkeys(words)), tuple(dict.fromkeys(rules))
