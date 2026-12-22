"""The P2 step 1 token and svara layer."""
from collections import Counter
import os
import re

import pytest

from shiksha_vedanga.join import decode, render
from shiksha_vedanga.text import load


DEVELOPMENT = {1, 2, 3, 5, 6, 7, 9, 10}
SOURCE = os.environ.get("SHIKSHA_RV_CSV")
SVARA_MARKS = "॒॑१३"


def _letters_only(text):
    return re.sub(f"[{SVARA_MARKS}]", "", text)


def _issue_kind(source_type, text, expected, actual):
    if re.search("र्[ऋॠ]", expected):
        return "र्ऋ spelling"
    if "इति" in text:
        return "इति words"
    if " " in text and "".join(render(decode(part)) for part in text.split()) == expected:
        return "spaces removed by the test"
    if source_type == "pada" and _letters_only(expected) == _letters_only(actual):
        if expected.count("॑") >= 2:
            return "two svaritas in one word"
        if re.search("॒[ंःँ]?$", expected):
            return "low mark at the end"
        return "other padapāṭha mark"
    return "other"


def _development_roundtrip():
    checked = 0
    issues = []
    for mantra in load(SOURCE, DEVELOPMENT):
        for source_type, texts in (
            ("samhita", mantra.samhita),
            ("pada", [word.raw for half in mantra.pada for word in half]),
        ):
            for text in texts:
                checked += 1
                expected = text.replace(" ", "").replace("ऽ", "")
                actual = render(decode(text))
                if actual != expected:
                    issues.append(
                        {
                            "kind": _issue_kind(source_type, text, expected, actual),
                            "source": source_type,
                            "text": text,
                            "expected": expected,
                            "actual": actual,
                            "id": mantra.id,
                        }
                    )
    return checked, issues


def test_decode_and_render_basic_tokens():
    assert decode("अ॒ग्नि॑") == [
        ["a", "A"],
        ["g", None],
        ["n", None],
        ["i", "S"],
    ]
    assert render(decode("अ॒ग्नि॑")) == "अ॒ग्नि॑"
    assert decode("न्य१॒॑घ्न्यस्य")[2] == ["a", "S"]
    assert render([["a", "S"], ["a", "U"]]) == "अ१॒॑अ"
    short_kampa = decode("उ॒क्थ्य१॒॑मुषो॒")
    assert short_kampa[6] == ["u", "U"]
    assert render(short_kampa) == "उ॒क्थ्य१॒॑मुषो॑"
    assert render(decode("रा॒यो॒३॒॑वनि॑")) == "रा॒यो॒३॒॑वनि॑"
    svarita_tokens = decode("चक्ष॑से॑")
    assert [token[1] for token in svarita_tokens if token[0] in set("aAiIuUfFxXeEoO")] == ["U", "A", "A"]
    assert decode("स्वः॑", after_svarita=True)[2] == ["a", "S"]
    assert render(decode("आ॒सी॒३त्")) == "आ॒सी॒३त्"
    assert render(decode("विन्दती३ँ")) == "विन्दती३ँ"
    assert render(decode("पुरःऽहितम्")) == "पुरःहितम्"


@pytest.mark.skipif(not SOURCE, reason="set SHIKSHA_RV_CSV to the source file")
def test_step1_development_round_trip_counts():
    checked, issues = _development_roundtrip()
    assert checked == 148450
    assert len(issues) == 471
    assert Counter(issue["kind"] for issue in issues) == Counter(
        {
            "two svaritas in one word": 71,
            "low mark at the end": 114,
            "other padapāṭha mark": 66,
            "र्ऋ spelling": 106,
            "इति words": 87,
            "spaces removed by the test": 17,
            "other": 10,
        }
    )
