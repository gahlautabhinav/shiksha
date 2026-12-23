"""Test 3 of docs/preregistration.md: the text of the pāṭhas against Sātavaḷekar 1940.

The typed pages were checked against the page images by three separate AI proofreaders (2026-12-23).
"""
import re

import pytest

from shiksha_vedanga.exam import units
from shiksha_vedanga.recite import recite
from shiksha_vedanga.text import pada_words, phonemes
from test_order import PASSAGES

PADA = [
    ("1.1.1", "अ॒ग्निम् । ई॒ळे॒ । पु॒रःऽहि॑तम् । य॒ज्ञस्य॑ । दे॒वम् । ऋ॒त्विज॑म्"),
    ("1.1.1", "होता॑रम् । र॒त्न॒ऽधात॑मम्"),
    ("1.10.1", "गाय॑न्ति । त्वा॒ । गा॒य॒त्रिणः॑ । अर्च॑न्ति । अ॒र्कम् । अ॒र्किणः॑"),
    ("1.10.1", "ब्र॒ह्माणः॑ । त्वा॒ । श॒त॒क्र॒तो॒ इति॑ शतऽक्रतो । उत् । वं॒शम्ऽइ॑व । ये॒मि॒रे॒"),
    ("1.20.1", "अ॒यम् । दे॒वाय॑ । जन्म॑ने । स्तोमः॑ । विप्रे॑भिः । आ॒स॒या"),
    ("1.20.1", "अका॑रि । र॒त्न॒ऽधात॑मः"),
    ("1.22.19", "विष्णोः॑ । कर्मा॑णि । प॒श्य॒त॒ । यतः॑ । व्र॒तानि॑ । प॒स्प॒शे"),
    ("1.22.19", "इन्द्र॑स्य । युज्यः॑ । सखा॑"),
    ("10.97.22", "ओष॑धयः । सम् । व॒द॒न्ते॒ । सोमे॑न । स॒ह । राज्ञा॑"),
    ("10.97.22", "यस्मै॑ । कृ॒णोति॑ । ब्रा॒ह्म॒णः । तम् । रा॒ज॒न् । पा॒र॒या॒म॒सि॒"),
]
MANTRAS = {"ओषधयः": ["10.97.22"], "अग्निम्": ["1.1.1", "1.20.1"], "विष्णोः": ["1.22.19"], "गायन्ति": ["1.10.1"]}

# Slips of the print, docs/rules.md part 3: (page, pāṭha, step) -> the page that prints the engine's form,
# or "owner" where the owner has ruled (2026-12-23).
SLIPS = {
    (794, "jata", "1-2-2-1-1-2"): 797,
    (796, "pushpa-mala", "2-1"): 795,
    (796, "pushpa-mala", "11-10"): 795,
    (798, "rekha", "2-3"): 792,
    (798, "rekha", "3-4"): 792,
    (805, "ghana", "2-3-3-2-2-3-4-4-3-2-2-3-4"): 794,
    (804, "ratha-tricakra", "2-1"): "owner",
    (806, "ghana", "12=12"): "owner",
}


def spelt(text):
    """units() without the three spelling differences allowed for print."""
    out = [list(u) for u in units(re.sub("[,;–()]", "", text))]
    if out[-1][0] == "M":  # at a pause the print writes ं or म्
        out[-1][0] = "m"
    for u, following in zip(out, out[1:]):
        if u[0] == "M" and following[0] == "s":
            u[0] = "~"
    return out


def compared(everything=False):
    """(page, pāṭha, unit number, step, matches) for every step on the pages.

    everything: also give the steps that are not on the page, as None, and the mantras."""
    for patha, page, lengths, words, rows in PASSAGES:
        mantras = MANTRAS[words[0]]
        halves = [pada_words(text + " ॥")[0] for id, text in PADA if id in mantras]
        got = [p for unit in recite(halves, patha, mantras[0], lengths=lengths) for p in unit]
        typed = []
        for k, (numbers, text) in enumerate(rows):
            steps = numbers.split(" · ")
            texts = [t for t in re.split("[।॥]| – ", text) if phonemes(t)] if len(steps) > 1 else [text]
            supplied = False
            for step, t in zip(steps, texts, strict=True):
                supplied |= "(" in t
                typed.append((k, step, None if supplied else t))
                supplied &= ")" not in t
        for part, (k, step, text) in zip(got, typed, strict=True):
            ok = None if text is None else spelt(part.text) == spelt(text)  # None: not on the page
            if everything:
                yield page, patha, k, step, ok, mantras
            elif ok is not None:
                yield page, patha, k, step, ok


def test_every_step_matches_the_page_but_the_listed_slips():
    rows = list(compared())
    assert {(page, patha, step) for page, patha, _, step, ok in rows if not ok} == set(SLIPS)
    raw = sum(ok for *_, ok in rows)
    # by definition all of them, once the line above has passed; the raw count is the real check
    corrected = sum(ok or bool(SLIPS[page, patha, step]) for page, patha, _, step, ok in rows)
    whole = {}
    for page, patha, k, _, ok in rows:
        whole[page, patha, k] = whole.get((page, patha, k), True) and ok
    assert (len(rows), raw, corrected) == STEPS
    assert (len(whole), sum(whole.values())) == UNITS


def test_avagraha_in_repetitions_is_where_the_page_has_it():
    checked = 0
    for patha, page, lengths, words, rows in PASSAGES:
        halves = [pada_words(text + " ॥")[0] for id, text in PADA if id in MANTRAS[words[0]]]
        said = {p.text for unit in recite(halves, patha, MANTRAS[words[0]][0], lengths=lengths) for p in unit}
        plain = lambda t: re.sub("[ ,;–()]", "", t).replace("म्", "ं")
        said = {plain(t) for t in said}
        for _, text in rows:
            for t in re.split("[।॥]", text):
                if "ऽ" in t and re.search("इति|ेति|ीति|इत्य|ेत्य", t):
                    assert plain(t) in said, t
                    checked += 1
    assert checked == 3
    assert said_iti("सु॒दुघा॑म्ऽइव") == "सु॒दुघा॑मि॒वेति॑ सु॒दुघा॑म्ऽइव"


def said_iti(word):
    return recite([pada_words(word + " ॥")[0]], "krama")[0][-1].text


@pytest.mark.parametrize(
    "pada, mantra, patha, there, absent",
    [  # RPr 10.5: a change that a neighbour causes is made only beside it
        ("अ॒सु॒र॒ । प्र॒चे॒तः॒ । राज॑न्", "1.24.14", "krama", ["असुर प्रचेतः", "प्रचेता राजन्"], ["असुर प्रचेता"]),
        ("अधि॑ । सानौ॑ । अव्ये॑", "9.86.3", "krama", ["अधि सानौ", "सानो अव्ये"], ["अधि सानो"]),
        ("परि॑ । कृ॒ण्व॒न्ति॒ । वे॒धसः॑", "9.64.23", "krama", ["परि ष्कृण्वन्ति", "कृण्वन्ति वेधसः"], ["। ष्कृ"]),
        ("योनि॑म् । अ॒रै॒क् । पन्था॑म्", "1.113.16", "krama", ["योनिमारै"], ["योनिमरै"]),
        # no र् from a rule that needs the pāda (1.99-100), in a join the text does not have
        ("वि । वः॒ । मदे॑", "10.21.1", "jata", ["मदे मदे वो वो मदे"], ["वर्व"]),
        # RPr 10.20: before इति a final न् keeps its form
        ("वन॒स्पती॑न्", "", "krama", ["वनस्पतीनिति"], ["ँ"]),
    ],
)
def test_a_change_goes_with_its_cause(pada, mantra, patha, there, absent):
    units = recite([pada_words(pada + " ॥")[0]], patha, mantra)
    text = re.sub("[॒॑]", "", " । ".join(p.text for unit in units for p in unit))
    assert all(t in text for t in there) and not any(t in text for t in absent), text


def test_a_repetition_already_in_the_padapatha_is_kept():
    assert said("दम्प॑ती इ॒वेति॒ दम्प॑तीऽइव । क्र॒तु॒ऽविदा॑", "jata")[1] == "दम्प॑ती इ॒वेति॒ दम्प॑तीऽइव"


@pytest.mark.parametrize(
    "pada, parts",
    [  # RPr 10.3-10.11 with Uvaṭa's examples; Staal 1961, p. 26 for ऊँ इत्यूँ
        ("आ । म॒न्द्रम् । आ । वरे॑ण्यम्", ["आ म॒न्द्रम्", "म॒न्द्रमा वरे॑ण्यम्", "आ वरे॑ण्यम्", "वरे॑ण्य॒मिति॒ वरे॑ण्यम्"]),
        ("मो इति॑ । सु । नः॒", ["मो षु णः॑", "मो इति॒ मो", "स्विति॒ सु", "न॒ इति॑ नः"]),
        ("निः । ऊँ॒ इति॑ । स्वसा॑रम् । अ॒कृ॒त॒ । उ॒षस॑म् । दे॒वी", ["निरु॒ स्वसा॑रमस्कृतो॒षस॑म्", "ऊँ॒ इत्यूँ॑", "स्वसा॑र॒मिति॒ स्वसा॑रम्", "अ॒कृ॒तेत्य॑कृत", "उ॒षसं॑ दे॒वी", "दे॒वीति॑ दे॒वी"]),
    ],
)
def test_long_krama_units(pada, parts):
    assert said(pada, "krama") == parts


def test_u_loses_its_hiatus_in_the_reversed_join():  # VV 13: इदमु त्यत् । त्यद्विदम्
    assert "त्यद्वि॒दमि॒दमु॒ त्यत्" in said("इ॒दम् । ऊँ॒ इति॑ । त्यत्", "jata")[0]


def test_kampa_in_a_reversed_join_is_kept_only_for_a_words_own_svarita():  # RV-SK-REV-06
    part = recite([pada_words("इ॒मे । हि । ॥")[0]], "jata")[0][0]
    assert "हि ही॑म इ॒मे" in part.text and "३" in part.other and "३" not in part.text
    part = recite([pada_words("त्वे । अ॒सु॒र्य॑म् ॥")[0]], "jata")[0][0]
    assert "१" in part.text and not part.other


def said(pada, patha):
    return [p.text for unit in recite([pada_words(pada + " ॥")[0]], patha) for p in unit]


@pytest.mark.parametrize(
    "pada, reversed_, source",
    [
        ("अ॒ग्निम् । ई॒ळे॒", "ई॒ळे॒ऽग्निम्", "REV-04; SAT 803"),
        ("राज॑न् । तम्", "तं राज॑न्", "general rule"),
        ("मो इति॑ । सु । नः॒", None, "VV 7: ṣatva and ṇatva only in natural order"),
    ],
)
def test_reversed_join(pada, reversed_, source):
    parts = said(pada, "mala")
    if reversed_:
        assert reversed_ in parts
    else:
        assert "मो षु" in parts[0] and "सु मो" in " ".join(parts) and "नः॒ सु" in " ".join(parts)


STEPS = (445, 437, 445)
UNITS = (143, 135)
