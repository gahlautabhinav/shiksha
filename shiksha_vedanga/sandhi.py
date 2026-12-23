"""Join layer: padapāṭha words -> saṃhitā text, with the rule ids used.

Rule ids are those of docs/rules.md, part 2. Numbers such as 2.21 are sūtras of the
Ṛgveda-Prātiśākhya. Only general rules live here; word lists carry their sūtra number.
"""
from functools import lru_cache
import re
from typing import NamedTuple

from .join import decode
from .lengthen import LONG as TO_LONG, is_absolutive, lengthen_inside, lengthens_final, openings, places
from .listed import listed, rewrite
from .text import phonemes

VOWELS = set("aAiIuUfFxeEoO")
LONG = {"a": "A", "i": "I", "u": "U", "f": "F", "A": "A", "I": "I", "U": "U", "F": "F"}
PARTICLE_U = ("U~", "Um")  # ऊँ इति, which maṇḍala 4 of the source text writes ऊम् इति
SEMIVOWEL = {"i": "y", "I": "y", "u": "v", "U": "v", "f": "r", "F": "r"}
VOICELESS = set("kKcCwWtTpPSzsH")
SIBILANTS = set("Szs")
THIRD = {"k": "g", "c": "j", "w": "q", "t": "d", "p": "b"}
NASAL = {"k": "N", "c": "Y", "w": "R", "t": "n", "p": "m"}
FOURTH = {"g": "G", "j": "J", "q": "Q", "d": "D", "b": "B"}

# Visarga that stands for r after a or ā, though the padapāṭha need not show it. RPr 1.78-103.
# Listed without their conditions only where the condition is not about accent or neighbours.
RHOTIC = set(
    # 1.81, 1.85, 1.91, 1.95 (first members of compounds are tested by the same forms)
    "prAtaH atsAH abiBaH "
    # 1.101
    "hotaH sanitaH potaH nezwaH sotaH savitaH netaH tvazwaH mAtaH janitaH BrAtaH trAtaH "
    "sTAtaH jaritaH DAtaH DartaH "
    # 1.102
    "jAmAtaH duhitaH dartaH praSAstaH avitaH pitaH dozAvastaH avaspartaH prayantaH "
    # 1.103
    "dIDaH aBAH avarIvaH adardaH dardaH adarDaH ajAgaH ajIgaH vAH apunaH punaH aspaH akaH "
    "spaH sasvaH ahaH sanutaH sabaH asvAH".split()
)
# a word fused with the particle u: its o is pragṛhya in the saṃhitā too, unlike the o of a
# vocative (RPr 1.68-70, 2.52-53). The words are collected from the development part by their meaning.
WITH_U = set("o mo no pro upo uto aTo so co eto ezo yo kvo apo imo iho evo daSo catto kaTo tapo avizwo janizwo aryamo tatro".split())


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
    if word == "akzAH":
        return accents[-1] != "U"  # 1.79
    if word == "vaDaH":
        return accents[0] == "U"  # 1.83
    if word == "kaH":
        return accents == ["A"]  # 1.84
    if word == "svaH":
        return accents == ["S"]  # 1.93
    return word in RHOTIC


def word_forms(word, inside=None):
    """The Forms of one padapāṭha word: one, or two for X इव. `inside` may change its tokens."""
    if not word.iti:
        fused = re.fullmatch(r"(.+)rity\1H", phonemes(word.first))  # आवरित्यावः
        if fused:
            text = re.sub("रि[॒॑]*त्य.*$", "ः", word.first)
            return [_form(decode(text))._replace(rhotic=True)]
        tokens = decode(word.first)
        if inside:
            inside(tokens)
        return [_form(tokens)]
    first = re.sub(" ?इ[॒॑]*वे[॒॑]*ति[॒॑]*$", "", word.first)
    iva = first != word.first or _bare(word.repeat).startswith("इवेत")
    text, from_r = (first, False) if iva else _cut_iti(word.first)
    tokens = decode(text)
    letters = _letters(tokens)
    if letters in PARTICLE_U:  # 1.75: ऊँ is how the padapāṭha shows the particle उ
        return [Form([["u", tokens[0][1]]], False, False, "u")]
    if iva:
        return [Form(tokens, True, False, letters), Form([["i", "A"], ["v", None], ["a", "A"]], False, False, "iva")]
    if letters[:-1] != word.letters[:-1] and word.repeat:
        tokens = decode(re.sub("^इत[िी]?[॒॑]*", "", word.repeat), bool(re.search("ति॑", word.raw)))
        letters = _letters(tokens)
    elif letters != word.letters:  # त इति ते: only the last vowel was changed by sandhi
        tokens[-1][0] = word.letters[-1]
        letters = word.letters
    if inside:
        if word.repeat and not any(t[0] == "+" for t in tokens):  # पुरुवसो इति पुरुऽवसो
            shown = [t[0] for t in decode(word.repeat)]
            shown = shown[len(shown) - shown.count("+") - len(tokens) :]  # without a fused इति
            if [c for c in shown if c != "+"][:-1] == [t[0] for t in tokens][:-1]:
                for i in (i for i, c in enumerate(shown) if c == "+" and shown[i - 1] != "m"):  # दम्पती stays
                    tokens.insert(i, ["+", None])
        inside(tokens)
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
    out.apart = bool(listed("apart", [whole], [""]))
    out.plain = bool(listed("plain-s", [whole], [""]))
    for i, p in enumerate(parts):
        name = _letters(p)
        if not out.plain:
            _inside(p)
        first = p is not parts[-1]  # 1.95: in a first member the accent does not matter
        rhotic = is_rhotic(p, name) or (first and name in ("antaH", "svaH", "vaDaH", "ahaH", "UDaH"))
        rhotic = rhotic and not (i and name == "svaH")  # 1.94
        after = parts[i + 1][0][0] if first else ""
        rhotic = rhotic or (name == "uzaH" and after in set("kKgGcCjJwWqQtTdDpPbBmn"))  # 1.80
        out.add(Form(p, False, rhotic, name), compound=True)
    if len(parts) > 1:
        _retroflex_n(out.tokens, len(parts[0]), parts[0])
    last = _letters(parts[-1])
    # 1.102: प्रयन्तः only as the divided word प्रऽयन्तः, not inside उपऽप्रयन्तः. 1.94: स्वः not as last member, प्रऽस्वः
    alone = len(parts) == 1 or last not in ("prayantaH", "svaH")
    rhotic = is_rhotic(out.tokens, whole) or (alone and is_rhotic(parts[-1], last))
    return Form(out.tokens, False, rhotic, whole)


def _inside(part):
    """Changes inside an undivided word, or inside one member of a compound."""
    changed = False
    for i in range(1, len(part) - 1):
        a, b, c = part[i - 1][0], part[i][0], part[i + 1][0]
        if b == "H" and c in "kp":  # 4.41
            part[i][0] = "z" if a in NAMIN else "s"
        elif b == "s" and i > 1 and a in NAMIN - {"e"} and part[i - 2][0] in "rvtTdDnls" and c not in "rfF":
            if not UNCHANGED.match(_letters(part[i:])):  # 5.20
                part[i][0] = "z"
                changed = True
                if c in "tTn":  # 5.11
                    part[i + 1][0] = {"t": "w", "T": "W", "n": "R"}[c]
    if changed:
        _retroflex_n(part, 0, [], undivided=True)  # 5.41


UNCHANGED = re.compile("sam|sadfS|spf|svar|sar|saM|sa[NYRnm][^aAiIuUfFeEoO]")  # 5.24-26
NAMIN = set("iIuUfFeoEO")  # 1.65: vowels that turn a following s into ṣ


def _retroflex_s(left, new, rhotic=False):
    """5.21-26: s at the start of a later member of a compound, after a namin vowel."""
    before = next((t[0] for t in reversed(left) if t[0] not in "Hzs"), "")
    word = _letters(new)
    if rhotic or (_letters(left).endswith("pftanA") and re.match("s[aA]h", word)):  # 5.22
        before = "r"
    if word[0] != "s" or before not in NAMIN | {"r"} or word[1:2] in ("r", "f", "F"):
        return False
    if UNCHANGED.match(word):
        return False
    if listed("keep-s-c", [_letters(left)], [word]):  # 5.27-28
        return False
    new[0][0] = "z"
    if word[1] in "tTn":  # 5.11
        new[1][0] = {"t": "w", "T": "W", "n": "R"}[word[1]]
    return True


def _external_s(left, right, new, before, following=""):
    """5.5-10: s of a separate word after a word of at most two syllables."""
    if new[0][0] != "s" or len(new) < 2:
        return False
    vowels = [t[0] for t in left.tokens if t[0] in VOWELS]
    last = left.whole[-1:]
    namin = NAMIN if right.whole == "su" and following == "naH" else NAMIN - {"e"}  # 5.8
    if len(vowels) > 2 or vowels[-1] not in namin or last not in NAMIN | {"H"}:
        return False
    if right.whole == "su":
        return True
    second = new[1][0]
    if second == "y":
        if left.whole == "u":  # 5.10: only after a stop or a nasal
            return before in STOPS | set("NYRnm")
        return vowels[-1] in "iufx"  # 5.9: not after a long vowel
    return second in "kn" or (second == "m" and "r" not in right.whole)


def _retroflex_n(tokens, start, first, undivided=False):
    """5.40-43: n in a later member of a compound, after ṛ r ṣ in the word. 5.47: not joined to y or a stop."""
    name, rest = _letters(first), _letters(tokens[start:])
    if re.match("karmani[zH]|dIrGanITe|.*hinomi$", _letters(tokens)):  # 5.48, 5.50
        return
    if not undivided:
        if re.match("nir[nR]i[jkg]", rest):
            start += 1
        elif name in ("tri", "SuBra", "yuzmA") or re.match("nABi|BAn(u|av|o)", rest):  # 5.46, 5.49, 5.52
            return
        if name in ("tveza", "puru") and re.match("n[^aAiIuUfFeEoO]*[aiuf]", rest):  # 5.51
            return
        if name in ("puraH", "punaH", "duH", "catuH", "jyotiH") and "h" not in rest and (
            sum(t[0] in VOWELS for t in tokens) > 3  # 5.53
        ):
            return
    block = set("cCjJYwWqQRtTdDnlSs")
    if _letters(first) in ("pari", "pra", "indra", "fzi"):  # 5.43
        block |= set("pPbBm")
    armed = False
    for i, t in enumerate(tokens):
        if t[0] in "fFrz":  # 5.40: not after k
            armed |= undivided or i == 0 or tokens[i - 1][0] != "k"
        elif t[0] == "n" and tokens[i - 1][0] in STOPS:
            armed = False
        elif t[0] == "n" and armed and i >= start and i + 1 < len(tokens) and tokens[i + 1][0] in VOWELS | {"v"}:
            t[0] = "R"
            armed = False
        elif t[0] in block:
            armed = False


STOPS = set("kKgGcCjJwWqQtTdDpPbBm")


def _merge_accent(a, b, short_i=False):
    """Accent of one vowel made from two (RPr 3.11-13, 3.16)."""
    if "U" in (a, b):
        return "S" if short_i and (a, b) == ("U", "A") else "U"
    return "S" if "S" in (a, b) else "A"


def _absorbs_inside(left, right, following=""):
    """2.35-37: अ absorbed inside a pāda. following: the word after `right`."""
    if re.search(".(aye|ayaH|ave|avaH)$", left):  # 2.37; "ending in", so not the words अयः and अवः alone
        return True
    # light a + light syllable; 2.35: it begins with y or v; 2.36: with any consonant, after -आवः
    if not re.match(("a[^aAiIuUfFxeEoOMH]" if left.endswith("AvaH") else "a[yv]") + "[aiuf]", right):
        return False
    if len(right) == 3 and right[2] in "aiuf" and following[:1] in VOWELS:  # its vowel is joined to the next
        return False
    return re.match("[^aAiIuUfFxeEoOMH]?([aAiIuUfFxeEoO]|$)", right[3:] + following) is not None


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

    def _n_after_s(self, left):
        """5.58: नः after षु, ष्म, and a word with ṣ whose last vowel was lengthened to ā."""
        if self.after[:1] != ["naH"] or self._listed("keep-n-n") or "C" in "".join(self.after[1:2]):
            return False
        letters = _letters(self.tokens[-len(left.tokens) :])
        if left.whole in ("su", "sma"):
            return letters[0] == "z"
        return "z" in letters and letters[-1] == "A" and left.whole[-1] == "a"

    # `_join` changes the end of self.tokens and the start of `new`.
    # It returns 1 when the first vowel of the new word is now inside the old last token.
    plain = False  # 5.29: a word whose s does not change
    before, after = [], []  # padapāṭha letters of the words around this join
    left_start = right_end = False
    mantra = ""
    pada = []  # the words of the left word's pāda up to it

    def _listed(self, kind, rules=None, id=""):
        """The sūtra of a listed join that fits here, or ""."""
        if not self.after:
            return ""
        found = listed(kind, self.before, self.after, self.pada_end, self.left_start, self.right_end, self.mantra)
        if found and rules is not None:
            rules.append(id)
        return found

    def _join(self, new, right, compound, rules):
        out, left = self.tokens, self.last
        if new and not compound:
            if self._listed("long", rules, "RV-SK-LEN-01") and new[0][0] == "a":
                new[0][0] = "A"
            if self._listed("n") and not self._listed("keep-n-n") and not ("C" in "".join(self.after[1:2]) and self.after[0] == "naH") or self._n_after_s(left):
                i = next((i for i, t in enumerate(new) if t[0] == "n"), None)
                if i is not None:
                    new[i][0] = "R"
                    rules.append("RV-SK-RTR-02")
        if not out or not new:
            return 0
        if compound and not self.plain and new[0][0] == "s" and out[-1][0] in NAMIN | {"H", "A"} and _retroflex_s(out, new, left.whole in KEEP_R):
            rules.append("RV-SK-RTR-01")
            if out[-1][0] == "H" and left.whole not in KEEP_R:
                out[-1][0] = "z"
        if not compound and self._s(left, right, new):
            new[0][0] = "z"
            if new[1][0] in "tTn":
                new[1][0] = {"t": "w", "T": "W", "n": "R"}[new[1][0]]
            rules.append("RV-SK-RTR-01")
        a, b = out[-1][0], new[0][0]
        if (compound and a in "aiuf" or left.whole in ("puru", "pfTu", "aDi")) and _letters(new).startswith("candr"):  # 4.84
            new.insert(0, ["S", None])
            return 0
        if compound and left.whole == "pari" and _letters(new).startswith("kf"):  # 4.85
            new.insert(0, ["z", None])
            return 0
        if compound and left.whole == "kakut" and _letters(new) == "mAn":  # 4.22
            out[-1][0] = "d"
            return 0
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
        if a == "m" and self._listed("drop-m", rules, "RV-SK-CON-09"):  # 4.83
            del out[-1]
            return 0
        if a == "m":
            samraj = compound and left.whole == "sam" and _letters(new).startswith("rA")  # 4.23
            if b not in VOWELS and not samraj:
                out[-1][0] = "M"
                rules.append("RV-SK-CON-03")
        elif a == "n":
            self._n(out, new, compound, rules)
        elif a in THIRD:
            self._stop(out, new, rules)
        elif a == "N" and b in VOWELS and out[-2][0] in "aiuf":
            out.append(["N", None])
            rules.append("RV-SK-CON-12")
        return 0

    def _s(self, left, right, new):
        if new[0][0] != "s" or len(new) < 2 or self._listed("keep-s"):
            return False
        return not self.pada_end and (  # 5.1: inside a pāda
            bool(self._listed("s"))
            or _external_s(left, right, new, self.tokens[-2][0] if len(self.tokens) > 1 else "", "".join(self.after[1:2]))
        )

    def _vowels(self, out, new, left, right, compound, rules):
        (a, x), (b, y) = out[-1], new[0]
        if self.apart:
            return 0
        if self._listed("hiatus-l", rules, "RV-SK-VOW-08"):
            out[-1][0] = LONG[a]
            return 0
        unite = self._listed("unite", rules, "RV-SK-VOW-08")
        if unite:
            left = left._replace(pragrhya=False)
        if not unite and self._listed("hiatus", rules, "RV-SK-VOW-08"):
            return 0
        if not unite and self._listed("hiatus~", rules, "RV-SK-VOW-08"):
            if left.whole == "eva":  # 2.66
                out[-1][0] = "A"
            out.append(["~", None])
            return 0
        if left.pragrhya:
            # 2.55: at the end of a three-syllable word it does not stay before इव
            three = sum(t[0] in VOWELS for t in left.tokens) == 3
            joins = three and left.whole != "bfhatI" or left.whole == "praDI"  # 2.74, 2.72
            if not (right.whole == "iva" and joins and a in "I"):
                rules.append("RV-SK-VOW-07")
                return 0
        if not compound and left.whole == "su" and b == "U":  # 2.57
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
            if len(out) > 1 and out[-2][0] == "L":  # 1.52: ḷ only between vowels, वीड्वङ्गः
                out[-2][0] = "q"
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

    apart = False  # 2.13, 2.74: the members of this compound do not join
    absorb = True  # set by samhita(): is this अ absorbed here?

    def _absorb(self, out, new, left, compound, rules):
        rules.append("RV-SK-VOW-06")
        if self._listed("noabs"):
            return 0
        if not (self.absorb and not compound or self._listed("abs") or _absorbs_inside(left.whole, _letters(new), "".join(self.after[1:2]))):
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
        if left.whole in ("vaH", "avaH", "AvaH") and {"vi", "apa"} & set(self.pada[:-1]):  # 1.99-100
            word = "".join(self.after[:1])
            left = left._replace(rhotic=not re.fullmatch("paTyA|maGonI|divi.*|cakzasA|made|pUrvaH.*|arcizA|atItfzAma", word))
        if self._listed("keep-H"):
            return 0
        if self._listed("to-r", rules, "RV-SK-CON-06"):
            out[-1][0] = "r"
            return 0
        if self._listed("to-o", rules, "RV-SK-CON-06"):
            del out[-1]
            v[0] = "o"
            return 0
        if self._listed("r") or self._listed("no-r"):  # by its neighbours: 1.82-96, 4.40
            left = left._replace(rhotic=not self._listed("no-r"))
        if self._listed("contract", rules, "RV-SK-VOW-08"):
            del out[-1]
            return self._vowels(out, new, left._replace(whole="sa"), Form(new), compound, rules)
        if b in "kKpP" and not (compound and left.whole in KEEP_R) and self._sibilant(left, new, compound):
            out[-1][0] = "z" if v[0] in NAMIN else "s"
            rules.append("RV-SK-CON-15")
            return 0
        if b in "tT" and v[0] in NAMIN and self._t(new, compound):
            out[-1][0] = "z"
            new[0][0] = {"t": "w", "T": "W"}[b]
            rules.append("RV-SK-RTR-01")
            return 0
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

    def _sibilant(self, left, new, compound):
        if compound:  # 4.41, 4.50
            if left.whole == "antaH":  # 4.41: not a visarga that stands for r; 4.62 names अन्तस्पथाः
                return _letters(new).startswith("paTA")
            return left.whole not in ("pUrvaH", "puraH", "pUH")
        if self.pada_end:  # 4.42: inside a pāda
            return False
        if self.after[:1] == ["kaH"] and new[1][1] != "A":  # 4.43 means the verb कः, 1.84, not "who"
            return False
        return self._listed("sib") and not self._listed("nosib")

    def _t(self, new, compound):
        if compound:  # 5.31
            return new[1][0] != "r"
        if self.pada_end or self._listed("keep-t"):  # 5.1: inside a pāda
            return False
        unaccented = next(t[1] for t in new if t[0] in VOWELS) == "A"
        return self._listed("t") or unaccented and self._listed("t-unaccented")  # 5.32

    def _n(self, out, new, compound, rules):
        b, v = new[0][0], out[-2][0]
        if not compound and b in VOWELS and self._listed("keep-n"):  # 4.73, against 4.65-71 only
            return
        if not compound and v in "IUF" and self._listed("n-r"):  # 4.69-71
            out[-1:] = [["~", None], ["r", None]]
            rules.append("RV-SK-CON-08")
        elif not compound and self._listed("n-H"):  # 4.78-79
            out[-1:] = [["~", None], ["H", None]]
            rules.append("RV-SK-CON-08")
        elif not compound and v == "A" and self._listed("drop-n"):  # 4.66, 4.68
            out[-1][0] = "~"
            rules.append("RV-SK-CON-08")
        elif v in "AIUF" and b in "ct" and self._listed("n-s") and not self._listed("keep-n-s"):
            out[-1:] = [["~", None], [{"c": "S", "t": "s"}[b], None]]  # 4.74, 4.76
            rules.append("RV-SK-CON-08")
        elif b in VOWELS:
            if v == "A" and not self.pada_end:  # 4.65, 4.80
                out[-1][0] = "~"
                rules.append("RV-SK-CON-08")
            elif v in "IU" and not self.pada_end:  # 4.70, 4.80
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


def samhita(words, lengthen=True, mantra="", stanza=(), eights=None):
    """Join the Words of one half-verse in natural order. Returns a Joined.

    mantra: its id, for the sūtras limited to the hymns of one seer (as 2.62, 7.41, 8.22).
    stanza: the Words of every half-verse of the mantra, to find its metre (17.25).
    eights: the share of pādas of 8 in the hymn, from share_of_eights(), for the same.
    `joins[i]` is the join between words i and i+1; X इव counts as one word.
    """
    if not words:
        return Joined()
    forms, starts, names, longer = samhita_forms(words, mantra, stanza, eights, lengthen)
    if not lengthen:
        return _fold(forms, starts)
    out = _fold([lengthened(g) if i in longer else g for i, g in enumerate(forms)], starts, names, mantra)
    for i in longer:
        out.joins[i][2].append("RV-SK-LEN-01")
    return out


def lengthened(group):
    """The Forms of a word with its last vowel lengthened."""
    tokens = [t[:] for t in group[-1].tokens]
    tokens[-1][0] = TO_LONG.get(tokens[-1][0], tokens[-1][0])
    return [*group[:-1], group[-1]._replace(tokens=tokens)]


def samhita_forms(words, mantra="", stanza=(), eights=None, lengthen=True):
    """(Forms of each word as in the saṃhitā but with its own last vowel, the words that begin a
    pāda, the names of the words, the words whose last vowel is lengthened before the next word)."""
    plain, draft, _ = _draft(tuple(words))
    place = _places(words, stanza, eights)
    starts = {i for i, p in enumerate(place) if p.start and i}
    if not lengthen:
        return plain, starts, None, set()
    names = ["u" if w.iti and w.letters in PARTICLE_U else w.letters for w in words]
    forms = []
    for i, w in enumerate(words):
        before, after = names[:i], names[i + 1 :]
        forms.append(word_forms(w, lambda t: lengthen_inside(t, before, after, place[i])))
    longer = set()
    for i, group in enumerate(forms[:-1]):
        last, following = group[-1], forms[i + 1][0].tokens
        if following[0][0] in VOWELS or last.pragrhya:
            continue
        light, single = _next_syllable(draft.tokens, draft.joins[i][0])
        absolutive = not words[i].iti and is_absolutive(decode(words[i].first))
        name = names[i] if last.whole != "u" else "u"
        if lengthens_final(name, names[:i], names[i + 1 :], place[i], light, single, absolutive, mantra):
            longer.add(i)
    for i, group in enumerate(forms):
        letters = _letters(group[0].tokens)
        changed = rewrite(names, i, letters, mantra)
        if changed and changed != letters:
            group[0] = group[0]._replace(tokens=_respell(group[0].tokens, changed))
    return forms, starts, names, longer


def _places(words, stanza, eights=None):
    def drafted(half):
        _, d, opens = _draft(tuple(half))
        return d.tokens, [0] + [j[0] for j in d.joins], opens

    others = []
    for half in stanza:
        try:
            if half:
                others.append(drafted(half))
        except Exception:  # a half-verse the engine cannot handle must not spoil the others
            continue
    return places(*drafted(words), others, eights)


def share_of_eights(stanzas):
    """The share of pādas of 8 in a hymn, each stanza first divided by itself. stanzas: as in samhita()."""
    sizes = []
    for stanza in stanzas:
        try:
            sizes += [p.size for half in stanza for p in _places(half, stanza) if p.start]
        except Exception:  # a half-verse the engine cannot handle tells nothing about the metre
            continue
    return sizes.count(8) / len(sizes) if sizes else None


@lru_cache(maxsize=512)  # the halves of a stanza are asked for again with each half, and for the hymn
def _draft(words):
    """The words joined without lengthening, and whether each may begin a pāda (17.27)."""
    plain = [word_forms(w) for w in words]
    bare = [not any(t[1] in ("U", "S") for t in group[0].tokens) for group in plain]
    names = ["u" if w.iti and w.letters in PARTICLE_U else w.letters for w in words]
    return plain, _fold(plain, set()), openings(names, bare)


def _respell(tokens, letters):
    """The same accents on new letters. A vowel that is lost was unaccented, or the last one."""
    accents = iter([t[1] for t in tokens if t[0] in VOWELS])
    return [[c, next(accents) if c in VOWELS else None] for c in letters]


def _fold(forms, starts, names=None, mantra=""):
    out = Joined()
    out.mantra = mantra
    for i, group in enumerate(forms):
        for k, form in enumerate(group):
            out.pada_end = out.absorb = k == 0 and i in starts
            out.before, out.after = (names[:i], names[i:]) if names and i and k == 0 else ([], [])
            out.pada = out.before[max((s for s in starts if s < i), default=0) :]
            out.left_start = i - 1 in starts or i == 1
            out.right_end = i + 1 in starts or i + 1 == len(forms)
            out.add(form)
            if k:
                out.joins.pop()
    return out


def _next_syllable(tokens, start):
    """(is the syllable that begins at `start` light, is there one consonant before its vowel)"""
    v = next((i for i in range(start, len(tokens)) if tokens[i][0] in VOWELS), len(tokens))
    after = 0
    for t in tokens[v + 1 :]:
        if t[0] in VOWELS:
            break
        after += 2 if t[0] in "MH" else 1
    return v < len(tokens) and tokens[v][0] in "aiufx" and after < 2, v - start == 1
