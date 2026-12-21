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


# ponytail: plain two-word krama steps. P2 must pass in the real step list, because
# units of 3+ words and iti after compounds (RV-SK-KRM-*, RV-SK-ITI-01/02) depend on the text.
def _steps(w):
    return _pairs(w) + [_iti(w[-1])]


def _samhita(w):
    return [[tuple(w)]]


def _pada(w):
    return [[(x,) for x in w]]


def _krama(w):
    return [_steps(w)]


def _jata(w):
    return [[(a, b, b, a, a, b)] for a, b in _pairs(w)] + [[_iti(w[-1])]]


def _krama_mala(w):
    if len(w) == 1:
        return _krama(w)
    mirror = [_iti(w[-1])] + [(b, a) for a, b in reversed(_pairs(w))]
    return [list(row) for row in zip(_steps(w), mirror)]


def _pushpa_mala(w):
    return [[(a, b), (b, a), (a, b), (ITI,)] for a, b in _pairs(w)] + [[_iti(w[-1])]]


def _shikha(w):
    units = _jata(w)
    for i in range(len(w) - 2):
        units[i] = [units[i][0] + (w[i + 2],)]
    return units


def _rekha(w):
    units, m = [], len(w) // 2
    for g in range(1, m + 1):
        group = tuple(w[g - 1 : 2 * g])
        units.append([group, group[::-1], group[:2]])
    return units + [_steps(w)[m:]]


def _dhvaja(halves):
    steps = [s for w in halves for s in _steps(w)]
    if len(steps) == 1:
        return [steps]
    return [[a, b] for a, b in zip(steps, reversed(steps))]


def _danda(w):
    pairs, units = _pairs(w), []
    if pairs:
        units.append(pairs[:1])
    for r in range(1, len(w)):
        units.append([tuple(reversed(w[: r + 1]))] + pairs[: r + 1])
    return units + [[_iti(w[-1])]]


def _ghana(w):
    units = [[(a, b, b, a, a, b, c, c, b, a, a, b, c)] for a, b, c in zip(w, w[1:], w[2:])]
    return units + _jata(w[-2:])


def _ghana_first(w):
    steps = _steps(w)
    return [steps[::-1] + steps[1:]]


def _ratha(wheels, ending_by_wheel=False):
    if len({len(w) for w in wheels}) != 1:
        raise NotEstablished("ratha is established for the Ṛgveda only for wheels of equal length")
    n = len(wheels[0])
    side_by_side = lambda steps: [s for row in zip(*steps) for s in row]
    pairs = [_pairs(w) for w in wheels]
    units = [
        side_by_side([p[:r] for p in pairs]) + [tuple(reversed(w[: r + 1])) for w in wheels]
        for r in range(1, n)
    ]
    steps = [_steps(w) for w in wheels]
    return units + [[s for w in steps for s in w] if ending_by_wheel else side_by_side(steps)]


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
    "rekha-mantra": lambda halves: _rekha([x for w in halves for x in w]),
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


def order(patha, lengths):
    """Units of `patha` for a mantra whose parts have these numbers of words, e.g. [6, 6]."""
    if patha not in PATHAS:
        raise ValueError(f"unknown pāṭha {patha!r}; known: {', '.join(PATHAS)}")
    if not lengths or any(not isinstance(n, int) or n < 1 for n in lengths):
        raise ValueError(f"lengths must be positive whole numbers, got {lengths!r}")
    parts, start = [], 1
    for n in lengths:
        parts.append(list(range(start, start + n)))
        start += n
    return PATHAS[patha](parts)


def show(units):
    """One line per unit: 1-2 · 6=6."""

    def part(p):
        if len(p) == 3 and p[1] == ITI:
            return f"{p[0]}={p[2]}"
        return "-".join(map(str, p))

    return "\n".join(" · ".join(map(part, u)) for u in units)
