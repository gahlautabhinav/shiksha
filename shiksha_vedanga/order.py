"""Order layer: pāṭha name + number of words -> word numbers and pauses. No Sanskrit here.

Rules: docs/rules.md, part 1 (RV-SK-ORD-*, RV-SK-PAUSE-*).

A *part* is a tuple of word numbers said without a pause: (1, 2, 2, 1, 1, 2).
(6, "iti", 6) is the last word repeated with iti, and ("iti",) is iti alone.
A *unit* is a list of parts with a pause after each. An order is a list of units.
Words are numbered from 1 through the whole mantra.
"""
ITI = "iti"


class NotEstablished(ValueError):
    """No Ṛgveda source gives this structure, so no text may be made for it."""


def _iti(word):
    return (word, ITI, word)


def _pairs(w):
    return list(zip(w, w[1:]))


class _Words(list):
    """Word numbers of one part of a mantra, and what the text says about them (see order())."""

    again = passed = back = frozenset()

    def __getitem__(self, i):
        got = super().__getitem__(i)
        if isinstance(i, slice):
            got = _Words(got)
            got.again, got.passed, got.back = self.again, self.passed, self.back
        return got


def _spread(w, pairs):
    """The pairs, each with the iti step of its first word after it if that word needs one
    (RV-SK-ITI-01, 09; print pp. 803, 806)."""
    again = getattr(w, "again", ())
    return [s for a, b in pairs for s in ([(a, b), _iti(a)] if a in again else [(a, b)])]


def _chain(w):
    """(unit, the words repeated with iti after it): units of two words, or more where a word is
    passed over (RV-SK-KRM-01, 02; ITI-01, 02, 04)."""
    out, start, last = [], 0, len(w) - 1
    said = {w[-1]}
    while start < last:
        end = start + 1
        while end < last and w[end] in w.passed:
            end += 1
        unit = tuple(w[start : end + 1])
        after = [x for x in unit[:-1] if x not in said and x not in w.back and (x in w.again or x in w.passed)]
        said.update(after)
        out.append((unit, [_iti(x) for x in after]))
        start = next((k for k in range(start + 1, end) if w[k] in w.back), end)
    return out


# ponytail: two-word steps for every pāṭha but krama and jaṭā: no source gives the others longer units.
def _steps(w):
    return _spread(w, _pairs(w)) + [_iti(w[-1])]


def _units(w, units):
    """One unit for each word but the last, then the iti steps as units of their own."""
    again = getattr(w, "again", ())
    out = []
    for a, unit in zip(w, units):
        out += [unit, [_iti(a)]] if a in again else [unit]
    return out + [[_iti(w[-1])]]


def _samhita(w):
    return [[tuple(w)]]


def _pada(w):
    return [[(x,) for x in w]]


def _krama(w):
    return [[s for unit, after in _chain(w) for s in [unit, *after]] + [_iti(w[-1])]]


def _jata(w):
    out = []
    for unit, after in _chain(w):
        out += [[unit + unit[::-1] + unit]] + [[s] for s in after]  # REV-07 for three words or more
    return out + [[_iti(w[-1])]]


def _krama_mala(w):
    if len(w) == 1:
        return _krama(w)
    mirror = [s if ITI in s else s[::-1] for s in reversed(_steps(w))]
    return [list(row) for row in zip(_steps(w), mirror)]


def _pushpa_mala(w):
    return _units(w, [[(a, b), (b, a), (a, b), (ITI,)] for a, b in _pairs(w)])


def _shikha(w):
    return _units(w, [[(a, b, b, a, a, b, *w[i + 2 : i + 3])] for i, (a, b) in enumerate(_pairs(w))])


def _rekha(w):
    units, m = [], len(w) // 2
    for g in range(1, m + 1):
        group = tuple(w[g - 1 : 2 * g])
        units.append([group, group[::-1], group[:2]])
    return units + [_steps(w[m:])]


def _dhvaja(halves):
    steps = [s for w in halves for s in _steps(w)]
    if len(steps) == 1:
        return [steps]
    return [[a, b] for a, b in zip(steps, reversed(steps))]


def _said(w, pairs):
    """A row of pairs. The last one's first word is repeated with iti only when more follows (p. 803)."""
    return _spread(w, pairs[:-1]) + pairs[-1:]


def _danda(w):
    pairs, units = _pairs(w), []
    if pairs:
        units.append(pairs[:1])
    for r in range(1, len(w)):
        units.append([tuple(reversed(w[: r + 1]))] + _said(w, pairs[: r + 1]))
    return units + [[_iti(w[-1])]]


def _ghana(w):
    units = [[(a, b, b, a, a, b, c, c, b, a, a, b, c)] for a, b, c in zip(w, w[1:], w[2:])]
    return _units(w, units + [[(a, b, b, a, a, b)] for a, b in _pairs(w)[-1:]])


def _ghana_first(w):
    steps = _steps(w)
    return [steps[::-1] + steps[1:]]


def _ratha(wheels, ending_by_wheel=False):
    if len({len(w) for w in wheels}) != 1:
        raise NotEstablished("ratha is established for the Ṛgveda only for wheels of equal length")
    n = len(wheels[0])
    # wheels may differ in their iti steps, so go pair by pair and let the iti step follow its row

    def rows(r, last):
        out = []
        for k in range(r):
            out += [(w[k], w[k + 1]) for w in wheels]
            if k + 1 < r or last:
                out += [_iti(w[k]) for w in wheels if w[k] in getattr(w, "again", ())]
        return out + ([_iti(w[-1]) for w in wheels] if last else [])

    units = [rows(r, False) + [tuple(reversed(w[: r + 1])) for w in wheels] for r in range(1, n)]
    return units + [[s for w in wheels for s in _steps(w)] if ending_by_wheel else rows(n - 1, True)]


def _wheels(count, what, ending_by_wheel=False):
    def make(parts):
        if len(parts) != count:
            raise NotEstablished(f"this ratha needs {count} {what}, got {len(parts)}")
        return _ratha(parts, ending_by_wheel)

    return make


def _ratha_two_mantras(parts):
    # The list is cut in the middle: the caller must give two mantras with as many half-verses each.
    half = len(parts) // 2
    if len(parts) % 2:
        raise NotEstablished("ratha of two mantras needs the same number of half-verses in each")
    return [u for a, b in zip(parts[:half], parts[half:]) for u in _ratha([a, b])]


def _whole(halves):
    out = _Words(x for w in halves for x in w)
    out.again = getattr(halves[0], "again", frozenset())
    return out


def _each(make):
    return lambda halves: [u for w in halves for u in make(w)]


# Each function takes the parts (half-verses, or pādas for the last two rathas) as lists of numbers.
PATHAS = {
    "samhita": _each(_samhita),
    "pada": _each(_pada),
    "krama": _each(_krama),
    "jata": _each(_jata),
    "mala": _each(_krama_mala),  # default kind: krama-mālā
    "pushpa-mala": _each(_pushpa_mala),
    "shikha": _each(_shikha),
    "rekha": _each(_rekha),
    "rekha-mantra": lambda halves: _rekha(_whole(halves)),
    "dhvaja": _dhvaja,
    "dhvaja-varga": _dhvaja,  # give the half-verses of the whole varga
    "danda": _each(_danda),
    "ratha": _wheels(2, "half-verses"),  # default kind: dvicakra on one mantra
    "ratha-dvicakra-two-mantras": _ratha_two_mantras,  # half-verses of the first, then of the second
    "ratha-tricakra": _wheels(3, "pādas", ending_by_wheel=True),
    "ratha-catushcakra": _wheels(4, "pādas", ending_by_wheel=True),
    "ghana": _each(_ghana),  # default kind: the second
    "ghana-first": _each(_ghana_first),
}


def order(patha, lengths, again=(), passed=(), back=()):
    """Units of `patha` for a mantra whose parts have these numbers of words, e.g. [6, 6].

    again: the words, besides the last of each part, that are repeated with iti (RV-SK-ITI-01).
    passed: the words a unit does not stop on (RV-SK-KRM-01, 02), used in krama and jaṭā.
    back: those of them that start the next unit instead of being repeated (RV-SK-ITI-04)."""
    if patha not in PATHAS:
        raise ValueError(f"unknown pāṭha {patha!r}; known: {', '.join(PATHAS)}")
    if not lengths or any(not isinstance(n, int) or n < 1 for n in lengths):
        raise ValueError(f"lengths must be positive whole numbers, got {lengths!r}")
    parts, start = [], 1
    for n in lengths:
        parts.append(_Words(range(start, start + n)))
        parts[-1].again, parts[-1].passed, parts[-1].back = map(frozenset, (again, passed, back))
        start += n
    return PATHAS[patha](parts)


def show(units):
    """One line per unit: 1-2 · 6=6."""

    def part(p):
        if len(p) == 3 and p[1] == ITI:
            return f"{p[0]}={p[2]}"
        return "-".join(map(str, p))

    return "\n".join(" · ".join(map(part, u)) for u in units)
