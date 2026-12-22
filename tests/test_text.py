"""The text layer on short samples, and on the whole development part when the source is at hand."""
import os
from collections import Counter

import pytest

from shiksha_vedanga.text import clean, correct, load, pada_words, phonemes, read_mantra, samhita_halves

DEVELOPMENT = {1, 2, 3, 5, 6, 7, 9, 10}  # maṇḍalas 4 and 8 are the hold-out


@pytest.mark.parametrize(
    "raw,want",
    [
        ("धीरा॑:", "धीराः॑"),  # colon typed for visarga; visarga before svara
        ("शस॑ं", "शसं॑"),
        ("वा॒श्राः\uf11fइ॑व", "वा॒श्राःऽइ॑व"),
        ("प़ञ्च॒", "पञ्च॒"),
        ("न्य१॒॑घ्न्यस्य", "न्य१॒॑घ्न्यस्य"),  # kampa digits are text
        ("चाकॢप्र", "चाकॢप्र"),
        ("त॒न्व१॒॑:", "त॒न्वः१॒॑"),  # the kampa digit goes with its svara
        ("ओ॒ण्यो॒३॒॑:", "ओ॒ण्योः॒३॒॑"),
        ("स्वध॒ा॒", "स्वधा॒"),  # svara typed before the vowel sign, and twice
        ("स॒खा॒य\uf130॒", "स॒खा॒यः॒"),
    ],
)
def test_clean(raw, want):
    assert clean(raw)[0] == want
    assert clean(want) == (want, [])


def test_unknown_characters_are_reported():
    assert clean("अग्निx")[1] == ["unexpected characters: U+0078"]
    assert clean("अग्नि\uf131") == ("अग्नि\uf131", ["unexpected characters: U+F131"])
    assert clean("अ॒ग्निः १ पूर्वे॑भिः")[1] == ["digit without a svara sign (1)"]
    assert clean("वा॒श्राः\uf11fइ॑व")[1] == ["private-use character read as ऽ (1)"]


def test_phonemes():
    assert phonemes("अ॒ग्निमी॑ळे पु॒रोहि॑तं") == "agnimILepurohitaM"
    assert phonemes("पु॒रःऽहि॑तम्") == "puraHhitam"


@pytest.mark.parametrize(
    "raw,first,repeat,letters",
    [
        ("वा॒जि॒नी॒व॒सू॒ इति॑ वाजिनीऽवसू", "वा॒जि॒नी॒व॒सू॒", "वाजिनीऽवसू", "vAjinIvasU"),
        ("ऊँ॒ इति॑", "ऊँ॒", "", "U~"),
        ("क॒रिति॑ कः", "क॒रिति॑", "कः", "kaH"),
        ("अ॒न्तरिति॑", "अ॒न्तरिति॑", "", "antaH"),
        ("न॒म॒स्य॒न्निति॑ नमस्यन्", "न॒म॒स्य॒न्निति॑", "नमस्यन्", "namasyan"),
        ("आ॒य॒जी इत्या॑ऽय॒जी", "आ॒य॒जी", "इत्या॑ऽय॒जी", "AyajI"),
        ("हरी॑ इ॒वेति॒ हरी॑ऽइव", "हरी॑ इ॒वेति॒", "हरी॑ऽइव", "harIiva"),
        ("त॒ इति॑ ते", "त॒", "ते", "te"),
        ("इन्द्रे॑षिते॒ इतीन्द्र॑ऽइषिते", "इन्द्रे॑षिते॒", "इतीन्द्र॑ऽइषिते", "indrezite"),
        ("उ॒प॒धी इ॒वेत्यु॑प॒धीऽइ॑व", "उ॒प॒धी", "इ॒वेत्यु॑प॒धीऽइ॑व", "upaDIiva"),
    ],
)
def test_iti_words(raw, first, repeat, letters):
    (word,), issues = pada_words(raw + " ॥१॥")
    assert (word.first, word.iti, word.repeat, word.letters) == (first, True, repeat, letters)
    assert issues == []


@pytest.mark.parametrize(
    "raw,count",
    [
        ("अ॒स्मे इति॑ यु॒वम्", 2),
        ("अतः इ॒तः", 2),
        ("हन्ति॑ हन्तु", 2),
        ("अ॒स्ति॒ अस्तु॑", 2),
        ("या॒ति॒ या", 2),
        ("भव॑ति भवः॑", 2),
        ("अ॒ग्निः इति॑ इन्द्रः॑ इति॑", 2),
    ],
)
def test_two_words_are_never_joined_by_mistake(raw, count):
    words, issues = pada_words(raw + " ॥")
    assert len(words) == count
    assert issues == [f"no daṇḍa between words: {raw}"]


def test_stray_signs_do_not_split_a_word():
    assert [w.raw for w in pada_words("दं॒सना॑ऽ वान्। धा॒र॒यत् ऽक्षि॑तिम् ॥")[0]] == [
        "दं॒सना॑ऽवान्",
        "धा॒र॒यत्ऽक्षि॑तिम्",
    ]
    (word,), issues = pada_words("नृ॒प॒ती॒ ऽइति॑ नृऽपती ॥")
    assert (word.first, word.repeat) == ("नृ॒प॒ती॒", "नृऽपती")
    assert issues == ["ऽ before इति dropped (1)"]


def test_missing_danda_is_split_and_reported():
    words, issues = pada_words("आ॒सी॒त् बा॒हू इति॑। वृ॒ष॒न् अ॒मुम् ॥४॥")
    assert [w.raw for w in words] == ["आ॒सी॒त्", "बा॒हू इति॑", "वृ॒ष॒न्", "अ॒मुम्"]
    assert len(issues) == 2


def test_verse_numbers_are_cut():
    assert samhita_halves("अ॒ग्निः पूर्वे॑भिः । स दे॒वान् ॥ १.१.२") == (
        ["अ॒ग्निः पूर्वे॑भिः", "स दे॒वान्"],
        [],
    )


RV_10_97_22 = (
    "ओष॑धयः॒ सं व॑दन्ते॒ सोमे॑न स॒ह राज्ञा॑ । यस्मै॑ कृ॒णोति॑ ब्राह्म॒णस्तं रा॑जन्पारयामसि ॥२२॥",
    "ओष॑धयः। सम्। व॒द॒न्ते॒। सोमे॑न। स॒ह। राज्ञा॑। यस्मै॑। कृ॒णोति॑। ब्रा॒ह्म॒णः। तम्। रा॒ज॒न्।"
    " पा॒र॒या॒म॒सि॒ ॥२२॥",
)


def test_half_verses_are_found():
    mantra = read_mantra("10.97.22", *RV_10_97_22)
    assert [len(h) for h in mantra.pada] == [6, 6]
    assert mantra.pada[1][0].raw == "यस्मै॑"
    assert mantra.issues == []


def test_half_verse_end_is_not_found_by_length_alone():
    mantra = read_mantra(  # RV 1.23.9. By length the cut would fall elsewhere.
        "1.23.9",
        "ह॒त वृ॒त्रं सु॑दानव॒ इन्द्रे॑ण॒ सह॑सा यु॒जा । मा नो॑ दुः॒शंस॑ ईशत ॥९॥",
        "ह॒त। वृ॒त्रम्। सु॒ऽदा॒न॒वः॒। इन्द्रे॑ण। सह॑सा। यु॒जा। मा। नः॒। दुः॒ऽशंसः॑। ई॒श॒त॒ ॥९॥",
    )
    assert [len(h) for h in mantra.pada] == [6, 4]


def test_row_with_two_mantras():
    row = ("अ॒ग्निः ॥ इन्द्रः॑ सोमः॑ ॥२॥", "अ॒ग्निः। इन्द्रः॑। सोमः॑ ॥२॥")
    first, second = (read_mantra("0.0.0", *row, which=k) for k in (0, 1))
    assert (first.samhita, len(first.pada[0])) == (["अ॒ग्निः"], 1)
    assert (second.samhita, len(second.pada[0])) == (["इन्द्रः॑ सोमः॑"], 2)


def test_corrections_must_fit():
    fixes = {("1.1.1", "pada"): [("क", "ख")]}
    assert correct("1.1.1", "pada", "अ क", fixes) == ("अ ख", ["corrected by the owner's ruling: क -> ख"])
    assert correct("1.1.2", "pada", "अ क", fixes) == ("अ क", [])
    with pytest.raises(ValueError):
        correct("1.1.1", "pada", "क क", fixes)


def test_empty_text_is_refused():
    with pytest.raises(ValueError):
        read_mantra("0.0.0", "॥१॥", "॥१॥")


SOURCE = os.environ.get("SHIKSHA_RV_CSV")
WORDS = 132012
ISSUES = {
    "no daṇḍa between words": 128,
    "corrected by the owner's ruling": 566,
    "half-verse end uncertain": 55,
    "private-use character read as ऽ": 186,
    "private-use character read as visarga": 1,
    "doubled svara sign dropped": 11,
    "svara sign before a vowel sign moved": 3,
    "space beside ऽ removed": 4,
    "ऽ before इति dropped": 1,
    "nukta dropped": 1,
    "ॠ typed for र्ऋ": 54,
    "digit without a svara sign": 5,
    "row holds 2 mantras; kept number 1": 2,
    "row holds 2 mantras; kept number 2": 2,
}


@pytest.mark.skipif(not SOURCE, reason="set SHIKSHA_RV_CSV to the source file")
def test_development_part():
    """Pins what the loader makes of the source, so that a change in the rules shows itself."""
    mantras = list(load(SOURCE, DEVELOPMENT))
    by_id = {m.id: m for m in mantras}
    assert len(mantras) == len(by_id) == 8247
    for m in mantras:
        assert len(m.samhita) == len(m.pada), m.id
        for half in m.pada:
            assert half and all(w.letters for w in half), m.id
        for text in m.samhita + [w.raw for h in m.pada for w in h]:
            assert clean(text)[0] == text, m.id

    assert sum(len(h) for m in mantras for h in m.pada) == WORDS
    kinds = Counter(i.split(":")[0].split(" (")[0] for m in mantras for i in m.issues)
    assert kinds == ISSUES

    # Half-verse ends that length alone puts in the wrong place, read against the saṃhitā.
    for id, first_words in {
        "1.4.3": ["अथ॑", "मा"],
        "1.17.1": ["इन्द्रा॒वरु॑णयोः", "ता"],
        "1.26.1": ["वसि॑ष्व", "सः"],
        "1.30.2": ["श॒तम्", "आ"],
        "6.44.23": ["अ॒यम्", "अ॒यम्"],
        "10.137.1": ["उ॒त", "उ॒त"],
    }.items():
        assert [h[0].raw for h in by_id[id].pada] == first_words, id
    # Two rows hold two mantras each.
    assert [by_id[f"5.24.{n}"].pada[0][0].raw for n in (1, 2, 3, 4)] == ["अग्ने॑", "वसुः॑", "सः", "तम्"]
    assert [by_id[f"5.24.{n}"].samhita[0].split()[0] for n in (1, 2, 4)] == ["अग्ने॒", "वसु॑र॒ग्निर्वसु॑श्रवा॒", "तं"]
