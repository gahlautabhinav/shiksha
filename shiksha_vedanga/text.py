"""Text layer: read the source text, clean its encoding, and give words and half-verses.

The source file is never changed. Repairs are reported in Mantra.issues, except three that only
give one spelling to the same sign: ":" typed for visarga, the order of visarga and svara, and
double spaces (docs/preregistration.md, normalising).
"""
import csv
from pathlib import Path
import re
from difflib import SequenceMatcher
from typing import NamedTuple

SVARA = "॒॑"  # anudātta sign, svarita sign
KAMPA = "१३"  # digits that carry svara for kampa, as in न्य१॒॑घ्न्यस्य
_LETTERS = "अ-ह"
_KNOWN = re.compile(f"[अ-हा-ौ्ृॄॢॣॠंःँऽ{SVARA}{KAMPA} ]")

_VOWELS = dict(zip("अआइईउऊऋॠऌएऐओऔ", "aAiIuUfFxeEoO"))
_SIGNS = dict(zip("ािीुूृॄॢेैोौ", "AiIuUfFxeEoO"))
_CONSONANTS = dict(
    zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ", "kKgGNcCjJYwWqQRtTdDnpPbBmyrlvSzshL")
)
_OTHER = {"ं": "M", "ः": "H", "ँ": "~", "्": ""}


def phonemes(text):
    """SLP1 letters without svara, avagraha, spaces or digits: अ॒ग्निम् -> agnim."""
    out = []
    for ch in text:
        if ch in _CONSONANTS:
            out += [_CONSONANTS[ch], "a"]
        elif ch in _SIGNS or ch == "्":
            out[-1:] = [_SIGNS[ch]] if ch in _SIGNS else []
        else:
            out.append(_VOWELS.get(ch) or _OTHER.get(ch, ""))
    return "".join(out)


def clean(text):
    """Return (text, issues) with one spelling for each sign."""
    issues = []

    def fix(pattern, new, why):
        nonlocal text
        text, n = re.subn(pattern, new, text)
        if n and why:
            issues.append(f"{why} ({n})")

    fix("\uf11f", "ऽ", "private-use character read as ऽ")
    fix("\uf130", "ः", "private-use character read as visarga")  # RV 7.97.8 सखायः
    fix("़", "", "nukta dropped")
    fix("(र्)?ॠ(?=[॒॑]|[क-ह])", "र्ऋ", "ॠ typed for र्ऋ")  # no word begins with ॠ
    fix(":", "ः", None)
    fix(r"\s+", " ", None)
    fix(f" ([{SVARA}])", r"\1 ", "svara sign after a space moved back")
    fix(f"([{SVARA}]+)([ा-ौॢॣ])", r"\2\1", "svara sign before a vowel sign moved")
    fix(f"([{SVARA}])\\1+", r"\1", "doubled svara sign dropped")
    fix(f"((?:[{KAMPA}]?[{SVARA}]+)+)([ंःँ])", r"\2\1", None)  # one order: visarga, then svara
    bare = len(re.findall(f"[{KAMPA}](?![{SVARA}])", text))
    if bare:
        issues.append(f"digit without a svara sign ({bare})")
    unknown = sorted({ch for ch in text if not _KNOWN.match(ch) and ch not in "।॥"})
    if unknown:
        issues.append("unexpected characters: " + " ".join(f"U+{ord(c):04X}" for c in unknown))
    return text.strip(), issues


def _mantras(text):
    """The texts closed by ॥, without verse numbers. A row should hold one; a few hold two."""
    return [t for t in text.split("॥") if re.search(f"[{_LETTERS}]", t)]


class Word(NamedTuple):
    """One word of the padapāṭha."""

    raw: str  # as written, e.g. वा॒जि॒नी॒व॒सू॒ इति॑ वाजिनीऽवसू
    first: str  # before इति. When sandhi has fused इति to it, that is left in place
    iti: bool
    repeat: str  # after इति, or "". Here too a fused इति is left in place

    @property
    def letters(self):
        """The word without its इति, in SLP1 letters."""
        if self.iti and not self.repeat and _plain(self.first).endswith("रिति"):
            return phonemes(self.first)[: -len("riti")] + "H"
        text = phonemes(self.repeat or self.first)
        twice = re.fullmatch(r"(.+)rity\1H", text)  # आवरित्यावः
        if twice:
            return twice[1] + "H"
        fused = re.match("(ivet|it)[yI]", text) if self.repeat and self.iti else None
        return phonemes(self.first) + fused[1][:-2].replace("iv", "iva") if fused else text


def _plain(text):
    return re.sub(f"[{SVARA}{KAMPA}]", "", text)


def _alike(a, b):
    """The same word, allowing for its last vowel, which sandhi changes: त इति ते."""
    return a[:-1] == b[:-1] or SequenceMatcher(None, a, b, False).ratio() > 0.7


# What इति looks like once sandhi has joined it: to the word before, and to the word after.
_AFTER = (("iti", ""), ("Iti", "i"), ("eti", "a"))
_BEFORE = (("ivety", "iva"), ("ivetI", "ivai"), ("ity", ""), ("itI", "i"))


def _word(tokens):
    """A Word if these space-separated tokens are one padapāṭha word, else None.

    With a repeat, the repeat must be the same word: a missing daṇḍa must not join two words.
    """
    raw = " ".join(tokens)
    plain = [_plain(t) for t in tokens]
    sound = [phonemes(t) for t in tokens]
    if sound[0].endswith("riti") and len(tokens) <= 2:  # अन्तरिति; करिति कः
        if len(tokens) == 1:
            return Word(raw, raw, True, "")
        if sound[0][: -len("riti")] + "H" == sound[1]:
            return Word(raw, tokens[0], True, tokens[1])
    if len(tokens) == 1:
        return Word(raw, raw, False, "")
    if plain[1] == "इति":  # X इति (X)
        if len(tokens) == 2:
            return Word(raw, tokens[0], True, "")
        if len(tokens) == 3 and _alike(sound[0], sound[2]):
            return Word(raw, tokens[0], True, tokens[2])
        return None
    head, last = "".join(sound[:-1]), sound[-1]
    for end, vowel in _AFTER:  # नमस्यन्निति नमस्यन्; हरी इवेति हरीऽइव
        if head.endswith(end) and _alike(head[: -len(end)] + vowel, last):
            return Word(raw, " ".join(tokens[:-1]), True, tokens[-1])
    if len(tokens) == 2:  # आयजी इत्याऽयजी; उपधी इवेत्युपधीऽइव
        for start, more in _BEFORE:
            before, vowel = (more[:3], more[3:]) if more.startswith("iva") else ("", more)
            if last.startswith(start) and _alike(head + before, vowel + last[len(start) :]):
                return Word(raw, tokens[0], True, tokens[1])
    return None


def _split_words(tokens):
    """Words of a segment where a daṇḍa is missing. इति stays with the word before it."""
    words = []
    for t in tokens:
        if words and _plain(t) == "इति":
            words[-1] = _word([words[-1].raw, t])
        else:
            words.append(_word([t]))
    return words


def pada_words(text):
    """Return (words, issues) for a padapāṭha line."""
    text, issues = clean("।".join(_mantras(text)))
    text, stray = re.subn(" ?ऽ ?(?=इति॑? )", " ", text)
    if stray:
        issues.append(f"ऽ before इति dropped ({stray})")
    text, joined = re.subn(" ?ऽ ?", "ऽ", text)[0], len(re.findall(" ऽ|ऽ ", text))
    if joined:
        issues.append(f"space beside ऽ removed ({joined})")
    words = []
    for segment in text.split("।"):
        tokens = segment.split()
        if not tokens:
            continue
        word = _word(tokens)
        if word:
            words.append(word)
        else:
            issues.append(f"no daṇḍa between words: {segment.strip()}")
            words += _split_words(tokens)
    return words, issues


def samhita_halves(text):
    """Return (half-verses, issues) for a saṃhitā line."""
    text, issues = clean("।".join(_mantras(text)))
    return [h.strip() for h in text.split("।") if re.search(f"[{_LETTERS}]", h)], issues


def _common(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def split_halves(words, halves):
    """Give each half-verse its words. Return (list of word lists, issues).

    The padapāṭha does not mark half-verses. At a half-verse end there is a pause, so the word
    before it and the word after it stand there almost unchanged: look for that place.
    """
    if len(halves) == 1:
        return [list(words)], []
    text = [phonemes(h) for h in halves]
    letters = [w.letters for w in words]
    done = [0]
    for x in letters:
        done.append(done[-1] + len(x))
    cuts, issues, total = [0], [], sum(map(len, text))
    for k in range(1, len(halves)):
        target = done[-1] * sum(map(len, text[:k])) / total
        last_cut = len(words) - (len(halves) - k)
        if cuts[-1] + 1 > last_cut:
            raise ValueError("fewer words than half-verses")

        def score(i):
            before = _common("".join(letters[cuts[-1] : i])[::-1], text[k - 1][::-1])
            after = _common("".join(letters[i:]), text[k])
            return min(before, 6) + min(after, 6), -abs(done[i] - target)

        ranked = sorted(range(cuts[-1] + 1, last_cut + 1), key=score, reverse=True)
        best = ranked[0]
        if score(best)[0] < 5 or (len(ranked) > 1 and score(ranked[1])[0] == score(best)[0]):
            issues.append(f"half-verse end uncertain: after word {best}, {words[best - 1].raw}")
        cuts.append(best)
    cuts.append(len(words))
    return [list(words[a:b]) for a, b in zip(cuts, cuts[1:])], issues


class Mantra(NamedTuple):
    id: str  # maṇḍala.sūkta.mantra
    samhita: list  # half-verses
    pada: list  # one list of Words for each half-verse
    issues: list


def read_mantra(id, samhita, pada, which=0):
    """`which`: the mantra to keep when the row holds more than one."""
    halves, issues = samhita_halves(samhita)
    words, more = pada_words(pada)
    if not halves or not words:
        raise ValueError(f"{id}: empty text")
    split, last = split_halves(words, halves)
    counts = [len(samhita_halves(m)[0]) for m in _mantras(samhita)]
    if len(counts) > 1:
        issues.append(f"row holds {len(counts)} mantras; kept number {which + 1}")
        start = sum(counts[:which])
        halves, split = (x[start : start + counts[which]] for x in (halves, split))
    return Mantra(id, halves, split, issues + more + last)


def _corrections(svara=True):
    """The owner's corrections. svara=False leaves out the two groups that rest on the saṃhitā."""
    rows = (Path(__file__).with_name("corrections.tsv")).read_text(encoding="utf-8").splitlines()
    fixes = {}
    for row in rows:
        if row and not row.startswith("#"):
            id, field, old, new, why = row.split("\t")
            if svara or not why.startswith(("svara: ", "letters: ")):
                fixes.setdefault((id, field), []).append((old, new))
    return fixes


def correct(id, field, text, fixes):
    """Apply the owner's corrections for this mantra. Returns (text, issues)."""
    issues = []
    for old, new in fixes.get((id, field), []):
        if text.count(old) != 1:
            raise ValueError(f"{id}: correction does not fit the source: {old}")
        text = text.replace(old, new)
        issues.append(f"corrected by the owner's ruling: {old} -> {new}")
    return text, issues


def load(path, mandalas=None, svara_fixes=True, hymn=None):
    """Read the source CSV. `mandalas` limits the read, so the hold-out can stay closed; `hymn`, such as
    "1.1", limits it to one hymn."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        previous, which, fixes = None, 0, _corrections(svara_fixes)
        for row in csv.DictReader(f):
            id = ".".join((row["Mandal"], row["Sukta"], row["Mantra"]))
            samhita, fixed = correct(id, "samhita", row["MantraText"], fixes)
            pada, more = correct(id, "pada", row["Padpath"], fixes)
            # Rows that hold two mantras come in pairs with the same text (RV 5.24).
            texts = _mantras(samhita)
            which = which + 1 if texts == previous and which + 1 < len(texts) else 0
            previous = texts
            if hymn not in (None, f"{row['Mandal']}.{row['Sukta']}"):
                continue
            if mandalas is None or int(row["Mandal"]) in mandalas:
                mantra = read_mantra(id, samhita, pada, which)
                yield mantra._replace(issues=fixed + more + mantra.issues)
