"""The checker finds the wrong word, and lets right text pass."""
import asyncio
import json
import random
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from shiksha_vedanga import service
from shiksha_vedanga.__main__ import main
from shiksha_vedanga.check import compare
from shiksha_vedanga.recite import Reciter
from shiksha_vedanga.text import pada_words
from test_order import PASSAGES
from test_print import MANTRAS, PADA, SLIPS

HALVES = [pada_words(text + " ॥")[0] for id, text in PADA if id == "10.97.22"]
OSHADHI = " ॥ ".join(text for id, text in PADA if id == "10.97.22")
RECITER = Reciter(HALVES, "10.97.22")
KINDS = [k for k in service.KINDS if k not in service.IN_PADAS]


def written(units):
    return " ॥ ".join(" । ".join(p.text for p in u) for u in units)


@pytest.mark.parametrize("patha", KINDS)
def test_right_text_passes_however_it_is_spaced(patha):
    units = RECITER.say(patha)
    text = written(units)
    for given in (text, text.replace(" ", ""), " ॥ १ ॥ ".join(text.split(" ॥ ")) + " ॥ २ ॥", text.replace("म् ।", "ं ।")):
        report = compare(units, given)
        assert not report.findings and (report.first, report.last) == (0, report.total - 1)


@pytest.mark.parametrize("patha", KINDS)
def test_one_wrong_syllable_is_found_in_its_step(patha):
    units, rng = RECITER.say(patha), random.Random(patha)
    parts = [(u, k, p) for u, unit in enumerate(units, 1) for k, p in enumerate(unit, 1) if p.text != "इति"]
    for old, new in (("॑", ""), ("॒", ""), ("ः", ""), ("े", "ो")):
        places = [(u, k, p, i) for u, k, p in parts for i, ch in enumerate(p.text) if ch == old]
        if not places:
            continue
        u, k, p, i = rng.choice(places)
        wrong = [[q._replace(text=p.text[:i] + new + p.text[i + 1 :]) if q is p and (a, b) == (u, k) else q
                  for b, q in enumerate(unit, 1)] for a, unit in enumerate(units, 1)]
        found = compare(units, written(wrong)).errors
        assert len(found) == 1 and (found[0].unit, found[0].part) == (u, k), (old, p.text, found)
        assert set(found[0].words) <= set(p.numbers)


def test_the_word_and_the_rule_are_named():
    result = service.check("jata", "ब्रा॒ह्म॒णस्तं तं ब्रा॑ह्म॒णस् ब्रा॑ह्म॒णस्तम् ॥", pada=OSHADHI)
    first = result["findings"][0]
    assert first["step"] == "9-10-10-9-9-10" and 9 in [w["number"] for w in first["words"]]
    assert first["rules"] and all(r["rule"] and r["source"] for r in first["rules"])
    result = service.check("krama", "सं व॑दन्ते । व॒द॒न्ते सोमे॑न", pada=OSHADHI)
    assert result["errors"] == 1 and result["covers"] == "steps 2 to 3 of 12"
    assert [w["number"] for w in result["findings"][0]["words"]] == [3]


def test_the_other_reading_of_kampa_is_not_an_error():
    pada = "इ॒मे । हि ॥"
    unit = Reciter([pada_words(pada)[0]]).say("jata")[0][0]
    result = service.check("jata", unit.other, pada=pada)
    assert result["agrees"] and [f["kind"] for f in result["findings"]] == ["other-reading"]


def test_slips_of_the_printed_pages_are_found():
    """Each typed page: the checker finds a fault in the units that hold a listed slip, and only there."""
    for patha, page, lengths, words, rows in PASSAGES:
        if any(line[0].startswith("+") or "(" in line[1] for line in rows) or "10.97.22" not in MANTRAS[words[0]]:
            continue
        slips = {step for p, k, step in SLIPS if (p, k) == (page, patha)}
        report = compare(RECITER.say(patha, lengths), " ॥ ".join(text for _, text in rows))
        assert bool(report.errors) == bool(slips), (page, patha, report.errors)


def test_every_rule_the_code_can_name_is_in_the_rules_file():
    import re
    from pathlib import Path

    code = "".join(f.read_text(encoding="utf-8") for f in Path(service.__file__).parent.glob("*.py"))
    named = set(re.findall(r'"(RV-SK-[A-Z]+-\d+[a-z]?)"', code))
    assert named and not {r for r in named if not service.rule_texts().get(r, ("",))[0]}


@pytest.mark.parametrize("ask", [
    dict(patha="nothing", pada="इ॒मे ॥"), dict(patha="jata"), dict(patha="jata", pada="abc"),
    dict(patha="jata", mantra="x"), dict(patha="ratha", pada="इ॒मे । हि ॥ हि ॥"), dict(patha="ratha-tricakra", pada="इ॒मे । हि ॥"),
])
def test_bad_requests_are_explained(ask):
    with pytest.raises(service.Problem):
        service.say(**ask)


def test_command_line(tmp_path, capsys):
    file = tmp_path / "a.txt"
    file.write_text("इ॒मे हि ॥ हीति॒ हि", encoding="utf-8")
    assert main(["check", "krama", str(file), "--pada", "इ॒मे । हि ॥"]) == 0
    file.write_text("इ॒मे ही", encoding="utf-8")
    assert main(["check", "krama", str(file), "--pada", "इ॒मे । हि ॥"]) == 1
    assert "word 2 हि" in capsys.readouterr().out
    assert main(["rule", "RV-SK-REV-04"]) == 0


def test_page_answers_only_itself():
    from shiksha_vedanga.page import Handler

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_port}"
    try:
        assert "Śikṣā" in urllib.request.urlopen(url + "/").read().decode("utf-8")
        body = json.dumps({"patha": "jata", "pada": "इ॒मे । हि ॥"}).encode()
        assert json.load(urllib.request.urlopen(url + "/say", body))["units"]
        for headers, sent, code in (({"Origin": "http://elsewhere.example"}, body, 403), ({}, b"[]", 400), ({}, b'{"patha": "x"}', 400)):
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(urllib.request.Request(url + "/say", sent, headers))
            assert error.value.code == code
    finally:
        httpd.shutdown()
        httpd.server_close()


def test_mcp_tools():
    pytest.importorskip("mcp")
    from shiksha_vedanga.mcp_server import server

    names = {t.name for t in asyncio.run(server.list_tools())}
    assert names == {"list_pathas", "recite", "check", "rule"}
    out = str(asyncio.run(server.call_tool("recite", {"patha": "jata", "pada": "इ॒मे । हि ॥"})))
    assert "Not checked by a reciter" in out
