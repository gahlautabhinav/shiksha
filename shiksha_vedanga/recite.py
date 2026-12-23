"""Recitation layer: the words of a mantra and the name of a pāṭha -> its text, with the rules used.

Joins in natural order are those of the saṃhitā (sandhi.py). Reversed joins (2-1) and turns (2-2)
are made from the separate words by the general rules (docs/rules.md, RV-SK-REV-*).
"""
from itertools import accumulate
import re
from typing import NamedTuple

from .join import decode, render
from .order import ITI, order
from .sandhi import LONG, PARTICLE_U, VOWELS, Form, Joined, _fold, lengthened, samhita_forms, word_forms

SAID_ITI = Form([["i", "U"], ["t", None], ["i", "A"]], False, False, "iti")


class Part(NamedTuple):
    numbers: tuple  # word numbers, as in order.py
    text: str
    rules: tuple  # for each join, the ids of its rules
    other: str = ""  # the text by the other reading of RV-SK-REV-06, where that differs
    starts: tuple = (0,)  # where each word begins, counted in letters


class _Half:
    """One half-verse, prepared once."""

    def __init__(self, words, mantra, stanza, eights):
        self.words, self.mantra = words, mantra
        self.forward, self.starts, self.names, self.longer = samhita_forms(words, mantra, stanza, eights)
        self.alone = [word_forms(w) for w in words]

    def shown(self, i, before, after):
        """The Forms of word i, where before and after say whether its own neighbours stand beside it.

        A change that a neighbour causes is made only beside that neighbour (RPr 10.5): a changed end
        needs the next word, a changed beginning the word before. A lengthened first vowel and द for ध
        (4.98) belong to the word itself."""
        if not before and not after:
            return self.alone[i]
        new, old = _sounds(self.forward[i]), _sounds(self.alone[i])
        rhyme = lambda s: s[max((k for k, x in enumerate(s) if x in VOWELS), default=0) :]
        end = rhyme(new) != rhyme(old)
        start = new[0] != old[0] and new[0] != LONG.get(old[0]) and (new[0], old[0]) != ("d", "D")
        return self.alone[i] if end and not after or start and not before else self.forward[i]

    def passed(self):
        """RV-SK-KRM-01, 02: (words a krama unit does not stop on, those that start the next unit).

        Not found: words split by another word (RPr 2.78), because that order is not made yet."""
        names, out = self.names, set()
        joined = _fold(self.forward, self.starts, names, self.mantra)
        first = [0] + [j[0] for j in joined.joins]  # where each word begins in the joined tokens
        nasal = lambda i: any(t[0] == "~" for t in joined.tokens[first[i] : first[i + 1] + 1])
        for i, name in enumerate(names[:-1]):
            before, after = names[i - 1] if i else "", names[i + 1]
            if (
                (len(name) == 1 and name in VOWELS and name != "o")
                or (name in ("su", "sma") and after == "naH" and joined.tokens[first[i]][0] == "z")
                or (name == "Im" and "RV-SK-CON-09" in joined.joins[i][2])
                or (name in ("skamBanena", "kamBanena") and before == "cit")
                or (name, after) in (("itaH", "siYcata"), ("AvaH", "tamaH"), ("svasAram", "akfta"))
                or (before, name) in (("svasAram", "akfta"), ("vIrAsaH", "etana"))
            ):
                out.add(i)
            sound = self.forward[i][0].tokens[0][0]
            if sound != self.alone[i][0].tokens[0][0] and sound == LONG.get(self.alone[i][0].tokens[0][0]):
                out |= {i, i + 1}
        out.discard(len(names) - 1)
        return out, {i for i in out if names[i] == "A" and not nasal(i)}

    def again(self, i):
        """RV-SK-ITI-01: with ऽ or इति in the padapāṭha, or changed inside. उ is repeated only as a
        word passed over."""
        word = self.words[i]
        return self.names[i] != "u" and (
            "ऽ" in word.raw or word.iti or _sounds(self.shown(i, True, False)) != _sounds(self.alone[i])
            or _sounds(self.shown(i, False, True)) != _sounds(self.alone[i])
        )


def _sounds(forms):
    return [t[0] for f in forms for t in f.tokens if t[0] not in "+3"]


class _Voice(Joined):
    """A Joined that can also make the joins the saṃhitā does not have."""

    natural = True
    # Readings that no source settles (REV-10, REV-05). The reciter's sheet shows both.
    n_before_t = True
    keep_pragrhya = True

    def __init__(self):
        super().__init__()
        self.level = []  # REV-06: svaritas made by a reversed join or a turn, said without kampa

    def _s(self, left, right, new):  # REV-02: no ṣatva from the neighbour
        return self.natural and super()._s(left, right, new)

    def _join(self, new, right, compound, rules):
        out = self.tokens
        if not self.natural and not compound:
            vowels = [t for t in out if t[0] in VOWELS][-1:] + [t for t in new if t[0] in VOWELS][:1]
            if not self.keep_pragrhya:
                self.last = self.last._replace(pragrhya=False)
            own = any(t[1] == "S" and not any(t is x for x in self.level) for t in vowels)
            freed = self.freed
            merged = self._sandhi(new, right, compound, rules)
            if freed:
                rules.append("RV-SK-REV-05")
            if "RV-SK-VOW-06" in rules:
                rules.append("RV-SK-REV-04")
            elif "RV-SK-VOW-04" in rules and self.last.whole[-1:] == "o":
                rules.append("RV-SK-REV-09")
            elif {"RV-SK-VOW-01", "RV-SK-VOW-02"} & set(rules):
                rules.append("RV-SK-REV-03")
            made = out[-1] if merged else next((t for t in new if t[0] in VOWELS), None)
            if not own and made and made[1] == "S":
                self.level.append(made)
            return merged
        return self._sandhi(new, right, compound, rules)

    def _sandhi(self, new, right, compound, rules):
        out = self.tokens
        # REV-10: print has राजंस्तम् for राजन् + तम्; the RPr has स् here only for listed words
        if self.n_before_t and not self.natural and not compound and out and new and out[-1][0] == "n" and new[0][0] == "t":
            out[-1:] = [["M", None], ["s", None]]
            rules.append("RV-SK-REV-10")
            return 0
        return super()._join(new, right, compound, rules)


def _add(out, forms, half=None, i=0, keep_n=False):
    """Add one word. half and i: its place in the text, if it follows the word before it there.

    keep_n: before इति a final न् keeps its own form (RPr 10.20): वनस्पतीनिति."""
    out.natural = half is not None
    out.freed = half is None and out.last is not None and out.last.whole == "u"  # REV-05: त्यद्विदम्
    if out.freed:
        out.last = out.last._replace(pragrhya=False)
    if half is None:
        out.pada = []  # no neighbour in the text, so no rule that looks at the pāda
    for k, form in enumerate(forms):
        first = half is not None and k == 0
        out.pada_end = out.absorb = first and i in half.starts if first else not k
        out.before, out.after = (half.names[:i], half.names[i:]) if first and i else ([], [])
        if first and i:
            out.mantra = half.mantra
            out.pada = out.before[max((s for s in half.starts if s < i), default=0) :]
            out.left_start = i - 1 in half.starts or i == 1
            out.right_end = i + 1 in half.starts or i + 1 == len(half.words)
        if half is None and k == 0:  # not the end of a pāda: only the general rules
            out.pada_end = keep_n
        out.add(form)
        if k:
            out.joins.pop()
        out.freed = False


def _with_iti(half, i):
    """X इति X (RV-SK-ITI-03, 05). The second time the word is shown as in the padapāṭha, with ऽ."""
    word, forms = half.words[i], half.alone[i]
    if half.names[i] == "u":  # ऊँ इत्यूँ
        forms = [Form([["U", "A"], ["~", None]], True, False, "U~")]
    out = _Voice()
    _add(out, forms)
    if word.iti and forms[-1].whole not in PARTICLE_U and forms[-1].whole != "u":  # so also शतक्रतो इति
        out.last = out.last._replace(pragrhya=out.last.pragrhya or out.last.whole[-1:] == "o")
    _add(out, [SAID_ITI], keep_n=True)
    if "ऽ" not in word.raw:
        _add(out, forms)
        return out, {}
    shown = [t[:] for t in decode(word.raw)]
    out.natural = False
    start = len(out.tokens)
    plain = [t for t in shown if t[0] != "+"]
    _add(out, [Form(plain, False, False, forms[0].whole)])
    # where ऽ stands, counted from the end, since only the start of the word can change
    marks, left = {}, len(plain)
    for t in shown:
        if t[0] == "+":
            marks[len(out.tokens) - left] = "ऽ"
        else:
            left -= 1
    return out, {k: v for k, v in marks.items() if k > start - 1}


def _written(out, gaps):
    """(Devanagari with spaces between words, and ऽ where अ was absorbed; the other reading or "")."""
    gaps = dict(gaps)
    for start, merged, rules in out.joins:
        if merged:
            if "RV-SK-VOW-06" in rules:
                gaps[start + 1] = "ऽ"
        elif out.tokens[start - 1][0] in VOWELS or out.tokens[start - 1][0] in "HM~":
            gaps.setdefault(start, " ")
    level = {i for i, t in enumerate(out.tokens) if any(t is x for x in out.level)}
    text, other = render(out.tokens, gaps, level), render(out.tokens, gaps)
    return text, "" if other == text else other


def _made(numbers, out, gaps):
    text, other = _written(out, gaps)
    before = [0, *accumulate(t[0] not in "+13" for t in out.tokens)]
    return Part(numbers, text, tuple(tuple(j[2]) for j in out.joins), other, (0, *(before[j[0]] for j in out.joins)))


def recite(halves, patha, mantra="", eights=None, lengths=None, iti=True):
    """The units of a pāṭha, each a list of Parts.

    halves: the Words of each half-verse, as in Mantra.pada. lengths: the parts the order works on,
    if they are not the half-verses (pādas for some rathas).
    iti: also repeat with इति the words of RV-SK-ITI-01, such as compounds.
    """
    return Reciter(halves, mantra, eights).say(patha, lengths, iti)


class Reciter:
    """A mantra prepared once, for saying it in several pāṭhas. See recite()."""

    def __init__(self, halves, mantra="", eights=None):
        ready = [_Half(tuple(h), mantra, halves, eights) for h in halves]
        self.where = [(half, i) for half in ready for i in range(len(half.words))]
        self.lengths = [len(h) for h in halves]
        self.again, self.passed, self.back, n = set(), set(), set(), 1
        for half in ready:
            self.again |= {n + i for i in range(len(half.words)) if half.again(i)}
            for found, more in zip((self.passed, self.back), half.passed()):
                found |= {n + i for i in more}
            n += len(half.words)
        self.parts = {}

    def say(self, patha, lengths=None, iti=True):
        lengths = lengths or self.lengths
        if sum(lengths) != len(self.where):
            raise ValueError(f"lengths {lengths} do not add up to {len(self.where)} words")
        if patha == "pada":  # the words exactly as the padapāṭha gives them
            words = [Part((n,), half.words[i].raw, ()) for n, (half, i) in enumerate(self.where, 1)]
            return [[words[p[0] - 1] for p in unit] for unit in order(patha, lengths)]
        units = order(patha, lengths, self.again if iti else (), self.passed, self.back)
        return [[self._part(p) for p in unit] for unit in units]

    def _part(self, numbers):
        if numbers not in self.parts:
            self.parts[numbers] = _part(numbers, self.where)
        return self.parts[numbers]


def _part(numbers, where):
    if numbers == (ITI,):
        return Part(numbers, "इति", ())
    if len(numbers) == 3 and numbers[1] == ITI:
        word = where[numbers[0] - 1][0].words[where[numbers[0] - 1][1]]
        if word.iti and word.repeat:  # the padapāṭha already gives the whole step
            return Part(numbers, word.raw, (("RV-SK-ITI-05",),))
        out, gaps = _with_iti(*where[numbers[0] - 1])
        return _made(numbers, out, gaps)
    out = _Voice()
    for k, n in enumerate(numbers):
        half, i = where[n - 1]
        after = numbers[k + 1 : k + 2] == (n + 1,) and i + 1 < len(half.words)
        before = k > 0 and numbers[k - 1] == n - 1 and i > 0
        forms = half.shown(i, before, after)
        if after and i in half.longer:
            forms = lengthened(forms)
        if before:
            _add(out, forms, half, i)
        else:
            _add(out, forms)
        if before and i - 1 in half.longer:
            out.joins[-1][2].append("RV-SK-LEN-01")
    return _made(numbers, out, {})
