"""The join layer: word forms, sandhi, and the rebuild exam on the development part."""
import os

import pytest

from shiksha_vedanga import exam, lengthen
from shiksha_vedanga.join import render
from shiksha_vedanga.listed import RULES
from shiksha_vedanga.sandhi import _draft, samhita, share_of_eights, word_forms
from shiksha_vedanga.text import pada_words

SOURCE = os.environ.get("SHIKSHA_RV_CSV")


def word(raw):
    return pada_words(raw + " ॥")[0][0]


@pytest.mark.parametrize(
    "raw, forms, pragrhya",
    [
        ("वा॒जि॒नी॒व॒सू॒ इति॑ वाजिनीऽवसू", ["वा॒जि॒नी॒व॒सू॒"], [True]),
        ("ऊँ॒ इति॑", ["उ॒"], [False]),
        ("ऊ॒म् इति॑", ["उ॒"], [False]),  # so written in maṇḍala 4; post-hold-out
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
        ("वी॒ळुऽअ॑ङ्गः", ["वी॒ड्व॑ङ्गः"], [False]),  # 1.52: ḷ only between vowels
        ("प्रा॒तः॒ऽसा॒वे", ["प्रा॒तः॒सा॒वे"], [False]),  # 5.22 needs a real r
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
        # post-hold-out: 4.84 names पुरु, पृथु and अधि as separate words (8.65.11); अभि is not one (9.97.50)
        ("अधि॑ । च॒न्द्रम् । बृ॒हत्", "अधि॑श्च॒न्द्रंबृ॒हत्", None),
        ("अ॒भि । च॒न्द्रा", "अ॒भिच॒न्द्रा", None),
        ("स॒साह॑ । यः", "सा॒साह॒यः", None),  # post-hold-out: 9.50, RV 5.25.6
        ("तत् । हि", "तद्धि", "RV-SK-CON-02"),
        ("वि । अ॒स्य॒", "व्य॑स्य", "RV-SK-VOW-02"),
        ("वायो॒ इति॑ । आ", "वाय॒वा", "RV-SK-VOW-04"),
        ("हरी॒ इति॑ । इन्द्र॑", "हरी॒इन्द्र॑", "RV-SK-VOW-07"),
        ("सर्वा॑न् । इन्द्र॑", "सर्वाँ॒इन्द्र॑", "RV-SK-CON-08"),
        # listed joins, with the examples of Uvaṭa: 2.69, 2.47, 4.61, 5.57, 7.33, 4.74
        ("सः । इत् । अ॒ग्ने॒ । अ॒स्तु॒", "सेद॑ग्नेअस्तु", "RV-SK-VOW-08"),
        # 2.68 and 2.69, RV 9.74.7 and 10.68.9; 2.69 names उषाम्, not एषाम् (10.88.8)
        ("सः । ई॒म् । अ॒भि", "सेम॒भि", "RV-SK-VOW-08"),
        ("सः । उ॒षाम्", "सोषाम्", "RV-SK-VOW-08"),
        ("सः । ए॒षा॒म्", "सए॑षाम्", "RV-SK-VOW-03"),
        # 1.102: a real r in प्रऽयन्तः only when it is the divided word (RV 1.76.4, 1.74.1)
        ("प्र॒ऽय॒न्तः॒ । ज॒नि॒तः॒", "प्र॒य॒न्त॒र्ज॒नि॒तः॒", None),
        ("उ॒प॒ऽप्र॒यन्तः॑ । अ॒ध्व॒रम्", "उ॒प॒प्र॒यन्तो॑अध्व॒रम्", None),
        # Uvaṭa's examples for 1.85, 1.94, 2.76, 4.22 and 6.15 (RV 10.69.10, 2.13.7, 5.12.4, 10.8.2, 10.108.3)
        ("अ॒बि॒भः॒ । उ॒पऽस्थे॑", "अ॒बि॒भ॒रु॒पस्थे॑", None),
        ("प्र॒ऽस्वः॑ । घृ॒तेन॑", "प्र॒स्वो॑घृ॒तेन॑", None),
        ("के । अस॑तः । वच॑सः", "कआस॑तो॒वच॑सः", "RV-SK-LEN-01"),
        ("क॒कुत्ऽमा॑न्", "क॒कुद्मा॑न्", None),
        ("की॒दृङ् । इन्द्रः॑", "की॒दृङ्ङिन्द्रः॑", "RV-SK-CON-12"),
        ("पु॒रु॒ऽसन्त्योः॑", "पु॒रु॒षन्त्योः॑", None),  # 5.30, RV 9.58.3
        # 4.73 keeps the n of अविद्वान् before a vowel only (RV 5.30.3)
        ("अवि॑द्वान् । शृ॒णव॑त्", "अवि॑द्वाञ्छृ॒णव॑त्", "RV-SK-CON-04"),
        ("ब्रा॒ह्म॒णः । अ॒स्य॒ । मुख॑म्", "ब्रा॒ह्म॒णो॑ऽस्य॒मुख॑म्", "RV-SK-VOW-06"),
        ("दि॒वः । पु॒त्रः", "दि॒वस्पु॒त्रः", "RV-SK-CON-15"),
        ("प्र । नो॒नु॒मः॒", "प्रणो॑नुमः", "RV-SK-RTR-02"),
        ("वि॒द्म । हि । त्वा॒", "वि॒द्माहित्वा॑", "RV-SK-LEN-01"),
        ("तान् । च॒", "ताँश्च॑", "RV-SK-CON-08"),
        # 5.10, 5.20, 7.33 (no lengthening before a conjunct, but एव is free of that), 8.15
        ("उत् । ऊँ॒ इति॑ । स्यः", "उदु॒ष्यः", "RV-SK-RTR-01"),
        ("सिस॑क्ति", "सिष॑क्ति", ""),
        # 2.37 needs a word that ends in अवः, not अवः itself; 9.33 holds for every form of अननु-
        ("अवः॑ । अ॒द्य", "अवो॑अ॒द्य", ""),
        ("अ॒न॒नु॒ऽदः", "अ॒ना॒नु॒दः", ""),
        ("यदि॑ । त्वम्", "यदि॒त्वम्", ""),
        ("ए॒व । त्वम्", "ए॒वात्वम्", "RV-SK-LEN-01"),
        ("वः॒ । च॒कृ॒म । भूरि॑", "व॒श्च॒कृ॒माभूरि॑", "RV-SK-LEN-01"),
        # 5.8, 5.12, 1.99 with its exceptions in 1.100, 1.96, all from Uvaṭa's examples
        ("ते । सु । नः॒ । म॒रुतः॑", "तेषुणो॑म॒रुतः॑", "RV-SK-RTR-01"),
        # 5.29, 5.48, 5.50
        ("अ॒भिऽस॑त्वा", "अ॒भिस॑त्वा", ""),
        ("दी॒र्घऽनी॑थे", "दी॒र्घनी॑थे", ""),
        ("प॒रि॒ऽहि॒नोमि॑", "प॒रि॒हि॒नोमि॑", ""),
        ("आपः॑ । हि । स्थ", "आपो॒हिष्ठ", "RV-SK-RTR-01"),
        ("वि । वः॒ । उ॒षसा॑", "विव॑रु॒षसा॑", "RV-SK-CON-06"),
        ("वि । वः॒ । मदे॑", "विवो॒मदे॑", "RV-SK-CON-06"),
        ("अ॒वः । म॒हः", "अ॒वर्म॒हः", "RV-SK-CON-06"),
    ],
)
def test_joins(pada, text, rule):
    joined = samhita(pada_words(pada + " ॥")[0])
    assert exam.units(render(joined.tokens)) == exam.units(text)
    if rule:
        assert rule in [r for _, _, rules in joined.joins for r in rules]


def test_metrical_lengthening():
    """RPr 8.39: sixth syllable of eight, before a light syllable; 8.41-47 list the exceptions."""
    place = lengthen.Place(False, False, 8, (6,))
    final = lambda word, light: lengthen.lengthens_final(word, ["x"], ["giraH"], place, light, True)
    assert final("vfRuta", True)
    assert not final("vfRuta", False)  # heavy syllable next
    assert not final("soma", True)  # listed in 8.45


def test_words_shown_with_iti_are_lengthened_inside():
    """9.1: the avagraha is only in the repeated form, पुरुवसो इति पुरुऽवसो."""
    words = pada_words("पु॒रु॒ह॒त॒ । पु॒रु॒व॒सो॒ इति॑ पुरुऽवसो । अ॒सु॒र॒ऽघ्नः॒ ॥")[0]
    assert "पु॒रू॒व॒सो॒" in render(samhita(words).tokens)


def test_no_pada_begins_with_an_unaccented_word():
    """RPr 17.27: in RV 5.35.8 the unaccented नः ends the first pāda; it cannot open the second."""
    words = pada_words("अ॒स्माक॑म् । इ॒न्द्र॒ । आ । इ॒हि॒ । नः॒ । रथ॑म् । अ॒व॒ । पुर॑म्ऽध्या ॥")[0]
    plain, draft, opens = _draft(tuple(words))
    place = lengthen.places(draft.tokens, [0] + [j[0] for j in draft.joins], opens)
    assert [i for i, p in enumerate(place) if p.start] == [0, 5]


def test_entry_limited_to_the_hymns_of_a_seer():
    """RPr 8.22: घ is not lengthened before सः in the hymns of Vimada."""
    place = lengthen.Place(False, False, 8, (3,))
    final = lambda mantra: lengthen.lengthens_final("Ga", ["x"], ["saH"], place, False, True, mantra=mantra)
    assert final("2.1.1/1") and not final("10.25.10/1")


def test_every_listed_rule_names_its_sutra():
    entries = [e.sutra for es in lengthen.TABLE.values() for e in es]
    entries += [r[0] for rules in RULES.values() for r in rules]
    assert len(entries) > 1300
    assert all(s.split(".")[0] in "1245789" and s.split(".")[1].isdigit() for s in entries)
    places = {r[5] for rules in RULES.values() for r in rules}
    assert places <= {"", "any", "in", "start", "left-start", "right-end", "start-or-end"}


def test_exam_notices_a_wrong_join():
    words = pada_words("अ॒ग्निम् । ई॒ळे॒ ॥")[0]
    joined = samhita(words)
    assert exam.compare(joined, "अ॒ग्निमी॑ळे") == (True, True, [(True, True)])
    assert exam.compare(joined, "अ॒ग्निमी॒ळे") == (True, False, [(True, False)])
    assert exam.compare(joined, "अ॒ग्निंई॑ळे") == (False, False, [(False, False)])


def test_holdout_is_guarded(capsys, monkeypatch, tmp_path):
    git = {"rev-parse --verify": "", "rev-parse HEAD": "abc", "status --porcelain": ""}
    monkeypatch.setattr(exam, "_git", lambda *args: git[" ".join(args[:2])])
    monkeypatch.setattr(exam, "OPENED", tmp_path / "holdout.txt")
    with pytest.raises(SystemExit):
        exam.main(["none.csv", "--holdout"])
    assert "stays closed" in capsys.readouterr().err
    git["rev-parse --verify"] = "abd"
    assert "not exactly" in exam.holdout_closed()
    git["rev-parse --verify"] = "abc"
    assert exam.holdout_closed() == ""
    exam.OPENED.write_text("opened")
    assert "already" in exam.holdout_closed()


def test_holdout_report_rehearsal(monkeypatch, tmp_path):
    """The one real run must not fail halfway, so it is tried here with a stand-in for the scoring."""
    asked = []

    def run(path, mandalas, svara_fixes=True, exceptions=True, o_list=True):
        asked.append((mandalas, exceptions, o_list))
        return dict.fromkeys(SCORES, 1), []

    monkeypatch.setattr(exam, "run", run)
    monkeypatch.setattr(exam, "holdout_closed", lambda: "")
    monkeypatch.setattr(exam, "OPENED", tmp_path / "holdout.txt")
    ask = ["none.csv", "--holdout", "--mismatches", str(tmp_path / "m.tsv")]
    with pytest.raises(SystemExit):  # the text cannot be read: the one opening is not used up
        exam.main(ask)
    assert not exam.OPENED.exists() and not asked
    monkeypatch.setattr(exam, "load", lambda path, mandalas: [])
    exam.main(ask)
    assert (tmp_path / "m.tsv").exists()
    assert asked == [({4, 8}, True, True), ({4, 8}, True, False), ({4, 8}, False, True)]
    text = exam.OPENED.read_text(encoding="utf-8")
    assert "optimistic" in text and "17.25" in text and text.count("half_letters") == 3 and "entries)" in text


def test_post_holdout_stands_apart(monkeypatch, tmp_path):
    monkeypatch.setattr(exam, "run", lambda *a, **k: (dict.fromkeys(SCORES, 1), []))
    monkeypatch.setattr(exam, "OPENED", tmp_path / "holdout.txt")
    monkeypatch.setattr(exam, "POST", tmp_path / "post.txt")
    with pytest.raises(SystemExit):  # not before the hold-out has been opened
        exam.main(["none.csv", "--post-holdout"])
    exam.OPENED.write_text("the score", encoding="utf-8")
    exam.main(["none.csv", "--post-holdout"])
    assert exam.OPENED.read_text(encoding="utf-8") == "the score"
    assert exam.POST.read_text(encoding="utf-8").startswith("POST-HOLD-OUT. Not the hold-out score")


def test_the_metre_of_the_hymn_divides_a_short_half_verse():
    """17.25: 10 + 10 syllables of RV 10.23.5 are two pādas of 11 in its hymn, so 7.33 lengthens पुरु."""
    words = pada_words("यः । वा॒चा । विऽवा॑चः । मृ॒ध्रऽवा॑चः । पु॒रु । स॒हस्रा॑ । अशि॑वा । ज॒घान॑ ॥")[0]
    assert "पु॒रू" in render(samhita(words, stanza=[words], eights=0.0).tokens)
    assert "पु॒रू" not in render(samhita(words, stanza=[words], eights=1.0).tokens)
    assert share_of_eights([[pada_words("इन्द्र॑म् ॥")[0]], []]) is not None and share_of_eights([]) is None


def test_exam_counts_what_the_engine_cannot_handle():
    good = pada_words("अ॒ग्निम् । ई॒ळे॒ ॥")[0]
    bad = [good[0], good[1]._replace(first="ई॒ळे॒,")]
    n, wrong = exam.score([("1/1", bad, "अ॒ग्निमी॑ळे", [bad], None), ("1/2", good, "अ॒ग्निमी॑ळे", [good], None)])
    assert (n["halves"], n["half_letters"], n["joins"], n["join_letters"]) == (2, 1, 2, 1)
    assert wrong[0][0] == "1/1" and "ValueError" in wrong[0][6]


def test_a_bad_half_verse_does_not_spoil_the_other():
    good = pada_words("अ॒ग्निम् । ई॒ळे॒ ॥")[0]
    bad = [good[0], good[1]._replace(first="ई॒ळे॒,")]
    n, _ = exam.score([("1/1", bad, "अ॒ग्निमी॑ळे", [bad, good], None), ("1/2", good, "अ॒ग्निमी॑ळे", [bad, good], None)])
    assert (n["halves"], n["half_letters"]) == (2, 1)


def test_exam_ignores_the_nasal_sign_only_for_final_m():
    m, n = (samhita(pada_words(p + " ॥")[0]) for p in ("तम् । दे॒वम्", "तान् । दे॒वान्"))
    assert exam.compare(m, "तन्दे॒वम्")[0] and exam.compare(m, "तंदे॒वम्")[0]
    assert exam.compare(n, "तान्दे॒वान्")[0] and not exam.compare(n, "तांदे॒वान्")[0]
    assert not exam.compare(m, "तंदे॒वम्\uf131")[0]


@pytest.mark.skipif(not SOURCE, reason="set SHIKSHA_RV_CSV to the source file")
@pytest.mark.parametrize("svara_fixes", [True, False])
def test_development_scores(svara_fixes):
    n, _ = exam.run(SOURCE, exam.DEVELOPMENT, svara_fixes)
    assert n == (SCORES if svara_fixes else SCORES | AS_TYPED)


# Pinned so that any change shows itself. A rule may raise these; note the change in the log.
SCORES = dict(
    halves=16438, joins=115596, changed=58586,
    half_letters=16056, half_svara=15553, join_letters=115260, join_svara=114699,
    base_letters=57551, base_svara=57010, changed_letters=58317, changed_svara=57760,
    visarga=194, visarga_letters=182, visarga_svara=180,
)
# without the owner's 302 svara and 506 letter corrections, which rest on the saṃhitā
AS_TYPED = dict(
    joins=115574, changed=58801,
    half_letters=15562, half_svara=14785, join_letters=114853, join_svara=113936,
    base_letters=57450, base_svara=56773, changed_letters=58192, changed_svara=57293,
    visarga_letters=181, visarga_svara=179,
)
