"""Join layer: padapāṭha words -> saṃhitā text, with the rule ids used.

Rule ids are those of docs/rules.md, part 2. Numbers such as 2.21 are sūtras of the
Ṛgveda-Prātiśākhya. Only general rules live here; word lists carry their sūtra number.
"""
import re
from typing import NamedTuple

from .join import decode
from .text import phonemes

VOWELS = set("aAiIuUfFxeEoO")
LONG = {"a": "A", "i": "I", "u": "U", "f": "F", "A": "A", "I": "I", "U": "U", "F": "F"}
SEMIVOWEL = {"i": "y", "I": "y", "u": "v", "U": "v", "f": "r", "F": "r"}
VOICELESS = set("kKcCwWtTpPSzsH")
SIBILANTS = set("Szs")
THIRD = {"k": "g", "c": "j", "w": "q", "t": "d", "p": "b"}
NASAL = {"k": "N", "c": "Y", "w": "R", "t": "n", "p": "m"}
FOURTH = {"g": "G", "j": "J", "q": "Q", "d": "D", "b": "B"}

# Visarga that stands for r after a or ā, though the padapāṭha need not show it. RPr 1.78-103.
# Listed without their conditions only where the condition is not about accent or neighbours.
RHOTIC = set(
    # 1.81, 1.91, 1.95 (first members of compounds are tested by the same forms)
    "prAtaH atsAH "
    # 1.101
    "hotaH sanitaH potaH nezwaH sotaH savitaH netaH tvazwaH mAtaH janitaH BrAtaH trAtaH "
    "sTAtaH jaritaH DAtaH DartaH "
    # 1.102
    "jAmAtaH duhitaH dartaH praSAstaH avitaH pitaH dozAvastaH avaspartaH prayantaH "
    # 1.103
    "dIDaH aBAH avarIvaH adardaH dardaH adaDaH ajAgaH ajIgaH vAH apunaH punaH aspaH akaH "
    "spaH sasvaH ahaH sanutaH sabaH asvAH".split()
)
# a word fused with the particle u: its o is pragṛhya in the saṃhitā too, unlike the o of a
# vocative (RPr 1.68-70, 2.52-53)
WITH_U = set("o mo no pro upo uto aTo so co eto ezo yo kvo apo imo iho evo daSo catto".split())


KEEP_R = {"svaH", "DUH", "pUH"}  # 4.39: r before a voiceless consonant too, in compounds


class Form(NamedTuple):
    """A word ready to be joined."""

    tokens: list  # [letter, accent]
    pragrhya: bool = False
    rhotic: bool = False
    whole: str = ""  # letters of the padapāṭha word


def _bare(text):
    return re.sub("[॒॑१३]", "", text)


def _letters(tokens):
    return "".join(t[0] for t in tokens if t[0] not in "+3")


def _cut_iti(text):
    """The word before इति, where the two may be fused. Returns (text, visarga is from r)."""
    text = re.sub(" ?इ[॒॑]*ति[॒॑]*$", "", text)
    text, n = re.subn("रि[॒॑]*ति[॒॑]*$", "ः", text)
    return re.sub("न्नि[॒॑]*ति[॒॑]*$", "न्", text), bool(n)


def is_rhotic(tokens, word):
    """RPr 1.76-103: does the final visarga stand for r?"""
    if word[-1:] != "H":
        return False
    if word[-2:-1] not in ("a", "A"):
        return True  # 1.76
    accents = [a for _, a in tokens if a]
    if word in ("antaH",):
        return accents[-1] == "U"  # 1.78
    if word == "vaDaH":
        return accents[0] == "U"  # 1.83
    if word == "kaH":
        return accents == ["A"]  # 1.84
    if word == "svaH":
        return accents == ["S"]  # 1.93
    return word in RHOTIC


def word_forms(word):
    """The Forms of one padapāṭha word: one, or two for X इव."""
    if not word.iti:
        fused = re.fullmatch(r"(.+)rity\1H", phonemes(word.first))  # आवरित्यावः
        if fused:
            text = re.sub("रि[॒॑]*त्य.*$", "ः", word.first)
            return [_form(decode(text))._replace(rhotic=True)]
        return [_form(decode(word.first))]
    first = re.sub(" ?इ[॒॑]*वे[॒॑]*ति[॒॑]*$", "", word.first)
    iva = first != word.first or _bare(word.repeat).startswith("इवेत")
    text, from_r = (first, False) if iva else _cut_iti(word.first)
    tokens = decode(text)
    letters = _letters(tokens)
    if letters == "U~":  # 1.75: ऊँ is how the padapāṭha shows the particle उ
        return [Form([["u", tokens[0][1]]], False, False, "u")]
    if iva:
        return [Form(tokens, True, False, letters), Form([["i", "A"], ["v", None], ["a", "A"]], False, False, "iva")]
    if letters[:-1] != word.letters[:-1] and word.repeat:
        tokens = decode(re.sub("^इत[िी]?[॒॑]*", "", word.repeat), bool(re.search("ति॑", word.raw)))
        letters = _letters(tokens)
    elif letters != word.letters:  # त इति ते: only the last vowel was changed by sandhi
        tokens[-1][0] = word.letters[-1]
        letters = word.letters
    form = _form(tokens)
    last = letters[-1]
    pragrhya = last in "IUe" or (last == "o" and letters in WITH_U)
    return [form._replace(pragrhya=pragrhya, rhotic=form.rhotic or from_r)]


def _form(tokens):
    """Join the members of a compound and return the Form."""
    parts, part = [], []
    for token in tokens:
        if token[0] == "+":
            parts.append(part)
            part = []
        else:
            part.append(token)
    parts.append(part)
    parts = [p for p in parts if p]
    whole = _letters(tokens)
    out = Joined()
    for i, p in enumerate(parts):
        name = _letters(p)
        first = p is not parts[-1]  # 1.95: in a first member the accent does not matter
        rhotic = is_rhotic(p, name) or (first and name in ("antaH", "svaH", "ahaH", "UDaH"))
        after = parts[i + 1][0][0] if first else ""
        rhotic = rhotic or (name == "uzaH" and after in set("kKgGcCjJwWqQtTdDpPbBmn"))  # 1.80
        out.add(Form(p, False, rhotic, name), compound=True)
    if len(parts) > 1:
        _retroflex_n(out.tokens, len(parts[0]), parts[0])
    return Form(out.tokens, False, is_rhotic(out.tokens, whole) or is_rhotic(parts[-1], _letters(parts[-1])), whole)


NAMIN = set("iIuUfFeoEO")  # 1.65: vowels that turn a following s into ṣ


def _retroflex_s(left, new):
    """5.21-26: s at the start of a later member of a compound, after a namin vowel."""
    before = next((t[0] for t in reversed(left) if t[0] not in "Hzs"), "")
    word = _letters(new)
    if word[0] != "s" or before not in NAMIN | {"r"} or word[1:2] in ("r", "f", "F"):
        return False
    if re.match("sam|spf|svar|sar|saM|sa[NYRnm][^aAiIuUfFeEoO]", word):  # 5.24-26
        return False
    new[0][0] = "z"
    if word[1] in "tTn":  # 5.11
        new[1][0] = {"t": "w", "T": "W", "n": "R"}[word[1]]
    return True


def _external_s(left, right, new):
    """5.5-7, 5.9-10: s of a separate word after a word of at most two syllables."""
    if new[0][0] != "s" or len(new) < 2:
        return False
    vowels = [t[0] for t in left.tokens if t[0] in VOWELS]
    last = left.whole[-1:]
    if len(vowels) > 2 or vowels[-1] not in NAMIN - {"e"} or last not in NAMIN | {"H"}:
        return False
    if right.whole == "su":
        return True
    second = new[1][0]
    if second == "y":
        return last in "iufx" and len(left.tokens) > 1
    return second in "kn" or (second == "m" and "r" not in right.whole)


def _retroflex_n(tokens, start, first):
    """5.40-43: n in a later member of a compound, after ṛ r ṣ in the word. 5.47: not before y or a stop."""
    block = set("cCjJYwWqQRtTdDnlSs")
    if _letters(first) in ("pari", "pra", "indra"):  # 5.43
        block |= set("pPbBm")
    armed = False
    for i, t in enumerate(tokens):
        if t[0] in "fFrz":
            armed = True
        elif t[0] == "n" and armed and i >= start and i + 1 < len(tokens) and tokens[i + 1][0] in VOWELS | {"v"}:
            t[0] = "R"
            armed = False
        elif t[0] in block:
            armed = False


def _merge_accent(a, b, short_i=False):
    """Accent of one vowel made from two (RPr 3.11-13, 3.16)."""
    if "U" in (a, b):
        return "S" if short_i and (a, b) == ("U", "A") else "U"
    return "S" if "S" in (a, b) else "A"


def _absorbs_inside(left, right, compound):
    """2.35-37: अ absorbed inside a pāda."""
    if re.search("(aye|ayaH|ave|avaH)$", left):  # 2.37
        return True
    # light a + light syllable; 2.35: it begins with y or v
    return bool(re.match("a[yv][aiuf]([^aAiIuUfFxeEoOMH]?[aAiIuUfFxeEoO]|$)", right))


class Joined:
    """Words joined so far. `joins` holds, for each join, where it stands and its rules."""

    def __init__(self):
        self.tokens = []
        self.last = None  # Form of the last word
        self.joins = []  # (index of the first token of the new word, merged, [rule ids])

    def add(self, form, compound=False):
        new = [t[:] for t in form.tokens]
        if self.last is None:
            self.tokens, self.last = new, form
            return self
        rules = []
        merged = self._join(new, form, compound, rules)
        self.joins.append((len(self.tokens) - merged, bool(merged), rules))
        self.tokens += new
        self.last = form
        return self

    # `_join` changes the end of self.tokens and the start of `new`.
    # It returns 1 when the first vowel of the new word is now inside the old last token.
    def _join(self, new, right, compound, rules):
        out, left = self.tokens, self.last
        if not out or not new:
            return 0
        if compound and new[0][0] == "s" and out[-1][0] in NAMIN | {"H"} and _retroflex_s(out, new):
            rules.append("RV-SK-RTR-01")
            if out[-1][0] == "H" and left.whole not in KEEP_R:
                out[-1][0] = "z"
        if not compound and not self.pada_end and _external_s(left, right, new):
            new[0][0] = "z"
            if new[1][0] in "tTn":
                new[1][0] = {"t": "w", "T": "W", "n": "R"}[new[1][0]]
            rules.append("RV-SK-RTR-01")
        a, b = out[-1][0], new[0][0]
        if b == "C" and a in VOWELS and (a in "aiufA" and (a != "A" or left.whole in ("A", "mA"))):
            new.insert(0, ["c", None])  # 6.3, 6.13
            rules.append("RV-SK-CON-14")
            return 0
        if a in VOWELS:
            if b in VOWELS:
                return self._vowels(out, new, left, right, compound, rules)
            return 0
        if a == "H":
            return self._visarga(out, new, left, compound, rules)
        if a == "m":
            samraj = compound and left.whole == "sam" and _letters(new).startswith("rA")  # 4.23
            if b not in VOWELS and not samraj:
                out[-1][0] = "M"
                rules.append("RV-SK-CON-03")
        elif a == "n":
            self._n(out, new, compound, rules)
        elif a in THIRD:
            self._stop(out, new, rules)
        elif a == "N" and b in VOWELS and out[-2][0] in "aiu":
            out.append(["N", None])
            rules.append("RV-SK-CON-12")
        return 0

    def _vowels(self, out, new, left, right, compound, rules):
        (a, x), (b, y) = out[-1], new[0]
        if left.pragrhya:
            # 2.55: at the end of a three-syllable word it does not stay before इव
            three = sum(t[0] in VOWELS for t in left.tokens) == 3
            if not (right.whole == "iva" and three and a in "I"):
                rules.append("RV-SK-VOW-07")
                return 0
        if not compound and left.whole == "su" and b in "uU":  # 2.57
            rules.append("RV-SK-VOW-07")
            return 0
        if left.whole == "u" and len(out) > 1 and out[-2][0] in VOWELS | {"y"}:
            rules.append("RV-SK-VOW-07")  # 2.56
            return 0
        if a in LONG and b in LONG and LONG[a] == LONG[b]:
            letter, rule = LONG[a], "RV-SK-VOW-01"
        elif a in "aA" and b in "iIuUeEoO":
            letter, rule = {"i": "e", "I": "e", "u": "o", "U": "o", "e": "E", "E": "E", "o": "O", "O": "O"}[b], "RV-SK-VOW-01"
        elif a in "aA":  # before ṛ
            out[-1][0] = "a"
            rules.append("RV-SK-VOW-05")
            return 0
        elif a in SEMIVOWEL:
            out[-1] = [SEMIVOWEL[a], None]
            if x in "US" and y == "A":
                new[0][1] = "S"
            rules += ["RV-SK-VOW-02", "RV-SK-SVR-05"]
            return 0
        elif a in "eo" and b == "a":
            return self._absorb(out, new, left, compound, rules)
        else:  # e ai o au before a vowel
            out[-1][0] = "a" if a in "eo" else "A"
            if a in "oO" and b not in "uUoO":
                out.append(["v", None])
                rules.append("RV-SK-VOW-04")
            else:
                rules.append("RV-SK-VOW-03")
            return 0
        out[-1] = [letter, _merge_accent(x, y, a == b == "i")]
        del new[0]
        rules += [rule, "RV-SK-SVR-04"]
        return 1

    absorb = True  # set by samhita(): is this अ absorbed here?

    def _absorb(self, out, new, left, compound, rules):
        rules.append("RV-SK-VOW-06")
        if not (self.absorb or _absorbs_inside(left.whole, _letters(new), compound)):
            return 0
        x, y = out[-1][1], new[0][1]
        out[-1][1] = "U" if y == "U" else ("S" if x in "US" else "A")
        del new[0]
        return 1

    def _visarga(self, out, new, left, compound, rules):
        b = new[0][0]
        v = out[-2]
        if left.whole == "UDaH" and (b in VOWELS or b not in VOICELESS):  # 1.97-98
            word = _letters(new)
            left = left._replace(rhotic=b != "r" and not re.match("aruzAs|atfRat|mahI", word))
        if left.whole in ("saH", "syaH", "ezaH") and b not in VOWELS and not compound:
            del out[-1]
            rules.append("RV-SK-CON-13")  # 2.8, 2.11-12
        elif compound and left.whole in KEEP_R:
            out[-1][0] = "r"
            rules.append("RV-SK-CON-06")
        elif b in VOICELESS:
            new_letter = {"c": "S", "C": "S", "w": "z", "W": "z", "t": "s", "T": "s"}.get(b)
            if new_letter:
                out[-1][0] = new_letter
                rules.append("RV-SK-CON-07")
        elif left.rhotic:
            if b == "r":
                del out[-1]
                v[0] = LONG.get(v[0], v[0])
            else:
                out[-1][0] = "r"
            rules.append("RV-SK-CON-06")
        elif v[0] == "A":
            del out[-1]
            rules.append("RV-SK-VOW-03" if b in VOWELS else "RV-SK-CON-06")
        elif b in VOWELS and b != "a":
            del out[-1]
            rules.append("RV-SK-VOW-03")
        else:
            del out[-1]
            v[0] = "o"
            rules.append("RV-SK-CON-06")
            if b == "a":
                return self._absorb(out, new, left, compound, rules)
        return 0

    def _n(self, out, new, compound, rules):
        b, v = new[0][0], out[-2][0]
        if b in VOWELS:
            if v == "A" and not self.pada_end:  # 4.65, 4.80
                out[-1][0] = "~"
                rules.append("RV-SK-CON-08")
            elif v in "IUF" and not self.pada_end:  # 4.70, 4.80
                out[-1:] = [["~", None], ["r", None]]
                rules.append("RV-SK-CON-08")
            elif v in "aiuf":
                out.append(["n", None])
                rules.append("RV-SK-CON-12")
        elif b in "cCjJ":
            out[-1][0] = "Y"
            rules.append("RV-SK-CON-04")
        elif b == "S":
            out[-1][0] = "Y"
            new[0][0] = "C"
            rules.append("RV-SK-CON-04")
        elif b == "s":  # 4.17
            out.append(["t", None])
            rules.append("RV-SK-CON-05")
        elif b == "l":
            out[-1:] = [["~", None], ["l", None]]
            rules.append("RV-SK-CON-04")

    pada_end = False  # set by samhita(): does a pāda end at this join?

    def _stop(self, out, new, rules):
        a, b = out[-1][0], new[0][0]
        if b in "NYRnm":
            out[-1][0] = NASAL[a]
            rules.append("RV-SK-CON-01")
        elif a == "t" and b in "cCjJlS":
            out[-1][0] = {"C": "c", "J": "j", "S": "c"}.get(b, b)
            if b == "S":
                new[0][0] = "C"
            rules.append("RV-SK-CON-04")
        elif b == "S":  # 4.4
            new[0][0] = "C"
            rules.append("RV-SK-CON-04")
        elif b == "h":
            out[-1][0] = THIRD[a]
            new[0][0] = FOURTH[THIRD[a]]
            rules.append("RV-SK-CON-02")
        elif b not in VOICELESS:
            out[-1][0] = "L" if a == "w" and b in VOWELS else THIRD[a]
            rules.append("RV-SK-CON-01")


def samhita(words):
    """Join the Words of one half-verse in natural order. Returns a Joined.

    `joins[i]` is the join between words i and i+1; X इव counts as one word.
    """
    forms = [word_forms(w) for w in words]
    ends = pada_ends(forms)
    out = Joined()
    for i, group in enumerate(forms):
        for k, form in enumerate(group):
            out.pada_end = out.absorb = k == 0 and i in ends
            out.add(form)
            if k:
                out.joins.pop()
    return out


def pada_ends(forms):
    """Word numbers at which a pāda probably begins. The text does not mark pādas, so this
    counts syllables: one pāda up to 13, else 8+8, 11+11, 12+12, 8+8+8, 12+8, 8+12."""
    syllables, total = [], 0
    for i, group in enumerate(forms):
        syllables.append(total)
        for form in group:
            total += sum(t[0] in VOWELS for t in form.tokens)
    if total < 14:
        return set()
    best = min(
        ((8,), (11,), (12,), (8, 16), (12, 20), (8, 20), (12, 24)),
        key=lambda cuts: _misfit(cuts, syllables, total),
    )
    return {_near(c, syllables)[1] for c in best}


def _near(cut, syllables):
    return min((abs(s - cut) + (0.1 if s < cut else 0), i) for i, s in enumerate(syllables))


def _misfit(cuts, syllables, total):
    last = {(8,): 16, (11,): 22, (12,): 24, (8, 16): 24, (12, 20): 28, (8, 20): 28, (12, 24): 36}[cuts]
    return abs(total - last) + 1.5 * sum(_near(c, syllables)[0] for c in cuts)
