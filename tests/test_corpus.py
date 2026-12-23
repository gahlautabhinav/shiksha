"""Trust levels and notes of the corpus rows (docs/preregistration.md, trust levels)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from build_corpus import printed_parts, rows
from shiksha_vedanga.text import read_mantra

OSHADHI = read_mantra(
    "10.97.22",
    "ओष॑धयः॒ सं व॑दन्ते॒ सोमे॑न स॒ह राज्ञा॑ । यस्मै॑ कृ॒णोति॑ ब्राह्म॒णस्तं रा॑जन्पारयामसि ॥",
    "ओष॑धयः । सम् । व॒द॒न्ते॒ । सोमे॑न । स॒ह । राज्ञा॑ । यस्मै॑ । कृ॒णोति॑ । ब्रा॒ह्म॒णः । तम् । रा॒ज॒न् । पा॒र॒या॒म॒सि॒ ॥",
)


def made(m, printed):
    if len(m.pada) == 1 and len(m.samhita) == 2:  # the padapāṭha above has no half-verse mark
        m = m._replace(pada=[m.pada[0][:6], m.pada[0][6:]])
    return {(r["patha"], r["half"]): r for r in rows(m, None, printed)[0]}


def test_a_row_is_printed_only_if_every_step_matches_the_page():
    got = made(OSHADHI, printed_parts())
    assert got["krama", 1]["trust"] == got["ghana", 2]["trust"] == got["danda", 1]["trust"] == "printed"
    assert got["jata", 1]["trust"] == "generated"  # p. 794 prints ओष॑धय॒स् सं


def test_without_a_page_only_natural_joins_that_match_are_rebuild_pass():
    got = made(OSHADHI, {})
    assert got["samhita", 1]["trust"] == "rebuild-pass" and got["pada", 2]["trust"] == "source"
    assert {r["trust"] for (p, _), r in got.items() if p not in ("samhita", "pada")} == {"generated"}
    wrong = made(OSHADHI._replace(samhita=["ओष॑धयः॒ सं व॑दन्ति॒ सोमे॑न स॒ह राज्ञा॑", OSHADHI.samhita[1]]), {})
    assert wrong["samhita", 1]["trust"] == "generated" and "samhita-differs" in wrong["jata", 1]["notes"]


def test_kampa_choice_is_marked():
    m = read_mantra("0.0.0", "इ॒मे हि ॥", "इ॒मे । हि ॥")
    got = made(m, {})
    assert "rule-choice" in got["jata", 1]["notes"].split() and "RV-SK-REV-06" in got["jata", 1]["rules"]
    assert "rule-choice" not in got["krama", 1]["notes"]
