"""The AI test's questions and scoring, tried with made-up answers. No model is called."""
import json
import os
import re
import sys
from pathlib import Path

import pytest

FOLDER = Path(__file__).resolve().parent.parent / "ai_test"
sys.path.insert(0, str(FOLDER))
import build
import run
import score

ASKED = [json.loads(x) for x in (FOLDER / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
PRODUCE = [q for q in ASKED if q["task"] == "produce" and q["condition"] == "plain"]
CORRECT = [q for q in ASKED if q["task"] == "correct" and q["condition"] == "plain"]


def text(q):
    return " ॥\n".join(" । ".join(u) for u in q["answer"]["units"]) + " ॥"


def test_the_set_is_as_registered():
    assert len(PRODUCE) == 25 and len(CORRECT) == 16 and len(ASKED) == 82
    kinds = [q["answer"]["kind"] for q in CORRECT]
    assert all(kinds.count(k) == 4 for k in ("order", "letters", "svara", "none"))
    for q in ASKED:  # the two conditions differ only by the order and the rules
        other = next(x for x in ASKED if x["id"] == q["id"].replace("-plain-", "-rules-"))
        a, b = q["prompt"].split("\n"), other["prompt"].split("\n")
        assert q["condition"] == "rules" or [x for x in a if x] == [x for x in b if x in a and x]


@pytest.mark.skipif("SHIKSHA_RV_CSV" not in os.environ, reason="needs the source text")
def test_the_questions_are_what_the_script_makes():
    assert json.loads(json.dumps(build.questions(os.environ["SHIKSHA_RV_CSV"]))) == ASKED


@pytest.mark.parametrize("q", PRODUCE, ids=lambda q: q["item"])
def test_produce_scoring(q):
    a, good = q["answer"], text(q)
    full = score.produce(a, good)
    assert full["svara"] and full["letters"] and full["order"] and full["steps"] == full["of"]
    printed, k = [list(u) for u in a["units"]], 0
    for u in printed:
        for i in range(len(u)):
            u[i] = a["printed"].get(str(k), u[i])
            k += 1
    assert score.produce(a, " ॥ ".join(" । ".join(u) for u in printed))["svara"]  # the page as printed
    bare = score.produce(a, good.replace("॒", "").replace("॑", ""))
    assert bare["letters"] and bare["order"] and not bare["svara"]
    assert not score.produce(a, re.split("[।॥]", good, maxsplit=1)[1])["svara"]  # a step is missing
    assert not score.produce(a, re.split("[।॥]", good, maxsplit=1)[1])["order"]
    for nothing in (None, "", "I do not know"):
        assert not score.produce(a, nothing)["order"]


@pytest.mark.parametrize("q", CORRECT, ids=lambda q: q["item"])
def test_correct_scoring(q):
    a = q["answer"]
    if a["kind"] == "none":
        assert score.correct(a, "none")["right"] and not score.correct(a, "1 | सम् | सं")["right"]
        return
    assert score.correct(a, f"{a['line']} | {a['wrong']} | {a['right']}") == dict(line=True, found=True, right=True)
    assert score.correct(a, f"{a['line']} | {a['wrong']} | {a['wrong']}") == dict(line=True, found=True, right=False)
    assert not score.correct(a, f"{a['line'] + 1} | {a['wrong']} | {a['right']}")["line"]
    assert not score.correct(a, "none")["right"] and not score.correct(a, None)["line"]


def test_one_word_is_enough_to_correct():
    a = dict(kind="svara", line=2, wrong="सोमे॑न सह", right="सोमे॑न स॒ह")
    assert score.correct(a, "2 | सह | स॒ह")["right"]
    assert score.correct(a, "2 | सोमे॑न | सो॒मेन") == dict(line=True, found=False, right=False)


def test_reading_the_tools_output():
    lines = lambda *x: "\n".join(map(json.dumps, x))
    ok = {"type": "result", "result": "A", "usage": {"output_tokens": 5}, "modelUsage": {"m": {}}}
    assert run.read("claude", lines(ok)) == ("A", {"m"}, {"output_tokens": 5}, False)
    assert run.read("claude", lines({"type": "assistant", "message": {"content": [{"type": "tool_use"}]}}, ok))[3]
    assert run.read("claude", lines({"type": "result", "is_error": True, "result": "limit"}))[0] is None
    said = {"type": "item.completed", "item": {"type": "agent_message", "text": "A"}}
    assert run.read("codex", lines(said, {"type": "turn.completed", "usage": {"output_tokens": 5}}))[0] == "A"
    assert run.read("codex", lines(said, {"type": "turn.failed"}))[0] is None
    assert run.read("agy", lines({"event": "result", "result": {"status": "ERROR", "response": ""}}))[0] is None
    assert run.read("codex", lines({"type": "item.completed", "item": {"type": "command_execution"}}, said))[3]
    assert run.read("agy", lines({"event": "result", "result": {"status": "SUCCESS", "response": "A"}}))[0] == "A"
    assert run.read("agy", lines({"event": "step_update", "step_update": {"step_type": "tool"}}, {"event": "result", "result": {"status": "SUCCESS", "response": "A"}}))[3]
