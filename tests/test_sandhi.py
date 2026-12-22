"""The join layer: word forms, sandhi, and the rebuild exam on the development part."""
import os

import pytest

from shiksha_vedanga import exam
from shiksha_vedanga.join import render
from shiksha_vedanga.sandhi import samhita, word_forms
from shiksha_vedanga.text import pada_words

SOURCE = os.environ.get("SHIKSHA_RV_CSV")


def word(raw):
    return pada_words(raw + " ॥")[0][0]


@pytest.mark.parametrize(
    "raw, forms, pragrhya",
    [
        ("वा॒जि॒नी॒व॒सू॒ इति॑ वाजिनीऽवसू", ["वा॒जि॒नी॒व॒सू॒"], [True]),
        ("ऊँ॒ इति॑", ["उ॒"], [False]),
        ("त॒ इति॑ ते", ["ते॒"], [True]),
        ("इन्दो॒ इति॑", ["इन्दो॑"], [False]),  # vocative: joined normally in the saṃhitā
        ("अथो॒ इति॑", ["अथो॑"], [True]),
        ("न॒म॒स्य॒न्निति॑ नमस्यन्", ["न॒म॒स्य॒न्"], [False]),
        ("ऋ॒तव॑री॒ इत्यृ॒तऽव॑री", ["ऋ॒तव॑री"], [True]),
        ("अ॒स्म॒यू इत्य॑स्म॒ऽयू", ["अ॒स्म॒यू"], [True]),
        ("इन्द्रे॑षिते॒ इतीन्द्र॑ऽइषिते", ["इन्द्रे॑षिते"], [True]),
        ("उ॒प॒धी इ॒वेत्यु॑प॒धीऽइ॑व", ["उ॒प॒धी", "इ॒व॒"], [True, False]),
        ("पु॒रःऽहि॑तम्", ["पु॒रोहि॑तम्"], [False]),
        ("सु॒ऽस्तु॒तिम्", ["सु॒ष्टु॒तिम्"], [False]),
    ],
)
def test_word_forms(raw, forms, pragrhya):
    got = word_forms(word(raw))
    assert [render(f.tokens) for f in got] == forms
    assert [f.pragrhya for f in got] == pragrhya


def test_visarga_from_r_is_known():
    assert word_forms(word("अ॒न्तरिति॑"))[0].rhotic
    assert word_forms(word("अ॒ग्निः"))[0].rhotic
    assert not word_forms(word("दे॒वः"))[0].rhotic


@pytest.mark.parametrize(
    "pada, text, rule",
    [
        # RV 1.1.1, 1.1.2, 1.1.9, 10.97.22 and others, as in the saṃhitā
        ("अ॒ग्निम् । ई॒ळे॒ । पु॒रःऽहि॑तम्", "अ॒ग्निमी॑ळेपु॒रोहि॑तम्", None),
        ("सः । नः॒ । पि॒ताऽइ॑व", "सनः॑पि॒तेव॑", "RV-SK-CON-13"),
        ("राज्ञा॑ । यस्मै॑", "राज्ञा॒यस्मै॑", None),
        ("सम् । व॒द॒न्ते॒", "संव॑दन्ते", "RV-SK-CON-03"),
        ("तत् । श॒क्रः", "तच्छ॒क्रः", "RV-SK-CON-04"),
        ("तत् । हि", "तद्धि", "RV-SK-CON-02"),
        ("वि । अ॒स्य॒", "व्य॑स्य", "RV-SK-VOW-02"),
        ("वायो॒ इति॑ । आ", "वाय॒वा", "RV-SK-VOW-04"),
        ("हरी॒ इति॑ । इन्द्र॑", "हरी॒इन्द्र॑", "RV-SK-VOW-07"),
        ("सर्वा॑न् । इन्द्र॑", "सर्वाँ॒इन्द्र॑", "RV-SK-CON-08"),
    ],
)
def test_joins(pada, text, rule):
    joined = samhita(pada_words(pada + " ॥")[0])
    assert exam.units(render(joined.tokens)) == exam.units(text)
    if rule:
        assert rule in [r for _, _, rules in joined.joins for r in rules]


def test_exam_notices_a_wrong_join():
    words = pada_words("अ॒ग्निम् । ई॒ळे॒ ॥")[0]
    joined = samhita(words)
    assert exam.compare(joined, "अ॒ग्निमी॑ळे") == (True, True, [(True, True)])
    assert exam.compare(joined, "अ॒ग्निमी॒ळे") == (True, False, [(True, False)])
    assert exam.compare(joined, "अ॒ग्निंई॑ळे") == (False, False, [(False, False)])


def test_holdout_is_guarded(capsys, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # no tag here
    with pytest.raises(SystemExit):
        exam.main(["none.csv", "--holdout"])
    assert "stays closed" in capsys.readouterr().err


@pytest.mark.skipif(not SOURCE, reason="set SHIKSHA_RV_CSV to the source file")
def test_development_scores():
    n, _ = exam.score(exam.halves(SOURCE, exam.DEVELOPMENT))
    assert n == SCORES


# Pinned so that any change shows itself. A rule may raise these; note the change in the log.
SCORES = dict(
    halves=16438, half_letters=12434, half_svara=11809,
    joins=115574, join_letters=111555, join_svara=110563,
    base_letters=57425, base_svara=56743,
    changed=58831, changed_letters=54952, changed_svara=53982,
)
