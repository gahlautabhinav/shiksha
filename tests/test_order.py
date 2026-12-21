"""Test 1 of docs/preregistration.md: the order layer against print, and its properties."""
import re
from pathlib import Path

import pytest

from shiksha_vedanga.order import ITI, PATHAS, NotEstablished, order, show
from shiksha_vedanga.text import phonemes

DATA = Path(__file__).parent / "data" / "satavalekar_1940"


def passages():
    for file in sorted(DATA.glob("*.txt")):
        words, passage = [], None
        for line in file.read_text(encoding="utf-8").splitlines():
            if line.startswith("@words"):
                words = line.split()[1:]
            elif line.startswith("@"):
                head = dict(x.split("=") for x in line[1:].split())
                lengths = [int(n) for n in head["lengths"].split(",")]
                passage = (head["patha"], int(head["page"]), lengths, words, [])
                yield passage
            elif line and not line.startswith("#"):
                numbers, text = line.lstrip("+").split(" | ")
                passage[4].append((numbers, text))


# list() first: the generator fills each passage only when it moves on.
PASSAGES = list(passages())
IDS = [f"{p[0]}-p{p[1]}" for p in PASSAGES]


def test_all_pathas_are_covered_by_print():
    same = {"dhvaja-varga"}  # described on p. 799, no text printed
    assert {p[0] for p in PASSAGES} == set(PATHAS) - same


@pytest.mark.parametrize("patha,page,lengths,words,units", PASSAGES, ids=IDS)
def test_order_matches_print(patha, page, lengths, words, units):
    printed = [
        " · ".join(p for p in numbers.split(" · ") if not p.startswith("!"))
        for numbers, _ in units
    ]
    assert show(order(patha, lengths)).splitlines() == [u for u in printed if u]


def firm(text):
    # Sandhi changes vowels, visarga, glides, nasals and final stops, so make those alike.
    # ś counts as t because त् + श is written च्छ.
    text = re.sub("[aAiIuUfFxeEoOHrvy]", "", phonemes(text))
    return text.translate(str.maketrans("dDcjJbBCgGMmYNR~zSqQL", "tttttpptkknnnnnnstttt"))


@pytest.mark.parametrize("patha,page,lengths,words,units", PASSAGES, ids=IDS)
def test_numbers_match_the_typed_text(patha, page, lengths, words, units):
    """Guards the typing: each step has the words that its numbers name.

    Vowels and svara are not checked here. They rest on reading the page.
    """
    for numbers, text in units:
        steps = numbers.split(" · ")
        texts = [t for t in re.split("[।॥]| – ", text) if phonemes(t)]
        if len(steps) == 1:  # one continuous unit; the page may still set a daṇḍa in it
            texts = [text]
        assert len(steps) == len(texts), (numbers, text)
        for step, typed in zip(steps, texts):
            said = [
                "इति" if x == ITI else words[int(x) - 1]
                for x in step.strip("!").replace("=", "-iti-").split("-")
            ]
            a, b = "".join(map(firm, said)), firm(typed)
            letters = iter(b)
            assert all(x in letters for x in a), ("a word is missing", step, a, b)
            assert len(b) - len(a) < len(said), ("something is too much", step, a, b)


def flat(units):
    return [x for unit in units for part in unit for x in part if x != ITI]


N = range(1, 41)
BY_HALF = [p for p in PATHAS if not p.startswith("ratha")]
RATHAS = {"ratha": 2, "ratha-dvicakra-two-mantras": 2, "ratha-tricakra": 3, "ratha-catushcakra": 4}


@pytest.mark.parametrize("patha", BY_HALF)
def test_every_word_is_said_and_nothing_else(patha):
    for n in N:
        for lengths in ([n], [n, 7], [3, n, 2]):
            assert set(flat(order(patha, lengths))) == set(range(1, sum(lengths) + 1))


@pytest.mark.parametrize("patha,wheels", RATHAS.items())
def test_ratha_covers_every_word(patha, wheels):
    for n in N:
        units = order(patha, [n] * wheels)
        assert set(flat(units)) == set(range(1, n * wheels + 1))
        assert len(units) == n


def test_start_and_end():
    for n in N:
        for patha in PATHAS:
            wheels = RATHAS.get(patha, 1)
            units = order(patha, [n] * wheels)
            first = n if patha == "ghana-first" else 1
            assert units[0][0][0] == first, (patha, n)
            last = units[-1][-1]
            if patha == "samhita":
                assert last == tuple(range(1, n + 1))
            elif patha == "pada":
                assert last == (n,)
            elif patha in ("mala", "dhvaja", "dhvaja-varga") and n > 1:
                assert last == ((2, 1) if patha == "mala" else (1, 2))
            else:
                assert last == (n * wheels, ITI, n * wheels), (patha, n)


def test_each_half_is_done_before_the_next():
    whole_mantra = {"dhvaja", "dhvaja-varga", "rekha-mantra"}
    for patha in set(BY_HALF) - whole_mantra:
        shifted = [
            [tuple(x if x == ITI else x + 5 for x in part) for part in unit]
            for unit in order(patha, [4])
        ]
        assert order(patha, [5, 4]) == order(patha, [5]) + shifted


def test_counts():
    """Number of words said, from the formulas in docs/rules.md."""
    for n in range(2, 41):
        said = lambda patha: len(flat(order(patha, [n])))
        assert said("samhita") == said("pada") == n
        assert said("krama") == 2 * n
        assert said("jata") == 6 * (n - 1) + 2
        assert said("mala") == 4 * n
        assert said("pushpa-mala") == 6 * (n - 1) + 2
        assert said("shikha") == 6 * (n - 1) + 2 + (n - 2)
        assert said("dhvaja") == 4 * n
        assert said("ghana") == 13 * (n - 2) + 6 + 2
        assert said("ghana-first") == 4 * n - 2


    for n in range(2, 41):
        groups = range(1, n // 2 + 1)  # group g has g+1 words, said twice, and then one pair
        rekha = sum(2 * (g + 1) + 2 for g in groups) + 2 * (n - n // 2)
        # each round: a reversed run of 2..n words and the pairs so far, at most n-1 of them
        danda = 2 + sum(size + 2 * min(size, n - 1) for size in range(2, n + 1)) + 2
        ratha = sum(2 * (size - 1) + size for size in range(2, n + 1)) + 2 * n
        assert len(flat(order("rekha", [n]))) == rekha
        assert len(flat(order("danda", [n]))) == danda
        assert len(flat(order("ratha", [n, n]))) == 2 * ratha


@pytest.mark.parametrize(
    "patha,lengths,want",
    [
        ("krama", [1], "1=1"),
        ("mala", [1], "1=1"),
        ("dhvaja", [1], "1=1"),
        ("danda", [1], "1=1"),
        ("ghana", [2], "1-2-2-1-1-2 / 2=2"),
        ("rekha", [3], "1-2 · 2-1 · 1-2 / 2-3 · 3=3"),
        ("rekha", [5], "1-2 · 2-1 · 1-2 / 2-3-4 · 4-3-2 · 2-3 / 3-4 · 4-5 · 5=5"),
        (
            "rekha",
            [7],
            "1-2 · 2-1 · 1-2 / 2-3-4 · 4-3-2 · 2-3 / 3-4-5-6 · 6-5-4-3 · 3-4"
            " / 4-5 · 5-6 · 6-7 · 7=7",
        ),
        (
            "danda",
            [7],
            "1-2 / 2-1 · 1-2 · 2-3 / 3-2-1 · 1-2 · 2-3 · 3-4 / 4-3-2-1 · 1-2 · 2-3 · 3-4 · 4-5"
            " / 5-4-3-2-1 · 1-2 · 2-3 · 3-4 · 4-5 · 5-6"
            " / 6-5-4-3-2-1 · 1-2 · 2-3 · 3-4 · 4-5 · 5-6 · 6-7"
            " / 7-6-5-4-3-2-1 · 1-2 · 2-3 · 3-4 · 4-5 · 5-6 · 6-7 / 7=7",
        ),
        (
            "dhvaja",
            [2, 3, 2],
            "1-2 · 7=7 / 2=2 · 6-7 / 3-4 · 5=5 / 4-5 · 4-5 / 5=5 · 3-4 / 6-7 · 2=2 / 7=7 · 1-2",
        ),
    ],
)
def test_sizes_that_are_not_in_print(patha, lengths, want):
    """Written out by hand from docs/rules.md, part 1."""
    assert show(order(patha, lengths)) == want.replace(" / ", "\n")


def test_ratha_of_seven_words():
    last_run, ending = show(order("ratha", [7, 7])).splitlines()[-2:]
    pairs = "1-2 · 8-9 · 2-3 · 9-10 · 3-4 · 10-11 · 4-5 · 11-12 · 5-6 · 12-13 · 6-7 · 13-14"
    assert last_run == pairs + " · 7-6-5-4-3-2-1 · 14-13-12-11-10-9-8"
    assert ending == pairs + " · 7=7 · 14=14"


def mirror(units):
    return [[part[::-1] for part in unit[::-1]] for unit in units[::-1]]


def test_reverse_symmetry():
    for n in range(2, 41):
        # jaṭā and ghana: the middle reversed run is the mirror of the run around it.
        for unit in order("jata", [n])[:-1]:
            a, b = unit[0][:2]
            assert unit[0] == (a, b) + (b, a) + (a, b)
        for unit in order("ghana", [n])[:-2]:
            assert unit[0][-3:] == unit[0][-6:-3][::-1] == (unit[0][0], unit[0][1], unit[0][6])
        # rekhā: every group is said forward and then backward.
        for unit in order("rekha", [n])[:-1]:
            assert unit[1] == unit[0][::-1] and unit[2] == unit[0][:2]
        # daṇḍa: every reversed run goes back to the first word.
        for r, unit in enumerate(order("danda", [n])[1:-1], start=2):
            assert unit[0] == tuple(range(r, 0, -1))
        # dhvaja and the first ghana read the same from both ends.
        rows = order("dhvaja", [n])
        assert [row[0] for row in rows] == [row[1] for row in rows][::-1]
        steps = order("ghana-first", [n])[0]
        assert steps == steps[::-1]
        # krama-mālā: the second column is the mirror of the krama.
        assert mirror([[row[1] for row in order("mala", [n])]]) == order("krama", [n])


def test_unequal_wheels_are_not_guessed():
    for patha, lengths in [
        ("ratha", [6, 5]),
        ("ratha", [6]),
        ("ratha", [6, 6, 6]),
        ("ratha-dvicakra-two-mantras", [6, 2, 5, 2]),
        ("ratha-dvicakra-two-mantras", [6, 2, 6]),
        ("ratha-tricakra", [3, 3]),
        ("ratha-catushcakra", [3, 3, 3, 4]),
    ]:
        with pytest.raises(NotEstablished):
            order(patha, lengths)


@pytest.mark.parametrize("patha,lengths", [("jataa", [3]), ("jata", []), ("jata", [0]), ("jata", [2.0])])
def test_bad_input(patha, lengths):
    with pytest.raises(ValueError):
        order(patha, lengths)
