"""The checker finds the wrong word, and lets right text pass."""
import asyncio
import json
import os
import random
import sys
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


@pytest.mark.parametrize("patha", service.KINDS)
def test_what_say_writes_passes_check(patha, tmp_path, capsys):
    pada, padas = OSHADHI, []
    if patha in service.IN_PADAS:
        padas = ["--padas", ",".join(["3"] * service.IN_PADAS[patha])]
        pada = " । ".join(w.raw for h in HALVES for w in h[:6])
        pada = " । ".join(pada.split(" । ")[: 3 * service.IN_PADAS[patha]])
    assert main(["say", patha, "--pada", pada, *padas]) == 0
    said = capsys.readouterr()
    first, *rest = said.out.splitlines()
    assert first.startswith("# ") and not any(line.startswith("#") for line in rest)
    assert ("by the cited rules" in first or patha == "pada") and "Not checked by a reciter" in first
    file = tmp_path / "said.txt"
    file.write_text(said.out, encoding="utf-8")
    assert main(["check", patha, str(file), "--pada", pada, *padas]) == 0
    assert "The text covers all of it" in capsys.readouterr().out


def test_lines_with_a_hash_are_skipped_and_nothing_else():
    plain = service.check("krama", "इ॒मे ही ॥\nहीति॒ हि ॥", pada="इ॒मे । हि ॥")
    assert plain["errors"] == 1
    assert service.check("krama", "# note ॥ इ॒मे\nइ॒मे ही ॥\n  # more\nहीति॒ हि ॥\n# end", pada="इ॒मे । हि ॥") == plain
    assert service.check("krama", "इ॒मे हि # ही", pada="इ॒मे । हि ॥")["errors"]  # only at the start of a line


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


def test_final_n_and_m_are_not_confused_at_a_pause():
    pada = "स॒ । तान् । दे॒वान् । दे॒वः ॥"
    right = service.say("krama", pada=pada)["text"]
    assert service.check("krama", right, pada=pada)["agrees"]
    assert "तान् ।" in right
    for wrong in ("ताम् ।", "तां ।"):
        assert not service.check("krama", right.replace("तान् ।", wrong, 1), pada=pada)["agrees"]


def test_layout_does_not_matter():
    steps = [p.text for u in RECITER.say("krama") for p in u]
    for text in ("\n".join(steps), " – ".join(steps), " ।१। ".join(steps), " (३) ".join(f"{s} ।" for s in steps), "२ " + " । ".join(steps)):
        assert service.check("krama", text, pada=OSHADHI)["agrees"], text


def test_odd_text_is_answered():
    for text in ("ा", "्", "॑", "123", ""):
        try:
            assert not service.check("krama", text, pada=OSHADHI)["agrees"]
        except service.Problem:
            pass


def test_svara_faults_name_svara_rules():
    found = service.check("krama", "ओष॑धयः॒ सम् । सं वदन्ते", pada=OSHADHI)["findings"]
    ids = [r["id"] for f in found for r in f["rules"]]
    assert "RV-SK-SVR-02" in ids and not any("-CON-" in r for r in ids)


@pytest.mark.parametrize("ask", [
    dict(patha="krama", pada=OSHADHI.replace("॥", "।") * 4), dict(patha="krama", pada=(OSHADHI + " ॥ ") * 4),
    dict(patha="jata", pada=OSHADHI, padas=(4, 4, 4)),
])
def test_too_much_text_is_refused_at_once(ask):
    with pytest.raises(service.Problem):
        service.say(**ask)


def test_part_of_a_text_is_not_called_complete():
    whole = service.say("krama", pada=OSHADHI)["text"]
    assert service.check("krama", whole, pada=OSHADHI)["complete"]
    assert not service.check("krama", whole.split("।", 1)[1], pada=OSHADHI)["complete"]


needs_text = pytest.mark.skipif("SHIKSHA_RV_CSV" not in os.environ, reason="needs the source text")


@needs_text
def test_samhita_is_checked_against_the_source():
    from shiksha_vedanga.text import load

    m = next(m for m in load(os.environ["SHIKSHA_RV_CSV"], hymn="1.28") if m.id == "1.28.2")
    engine = service.say("samhita", "1.28.2")["text"]
    assert not service.check("samhita", engine, "1.28.2")["agrees"]
    assert service.check("samhita", " ॥ ".join(m.samhita), "1.28.2")["agrees"]


@needs_text
def test_notes_are_those_of_the_corpus():
    from itertools import groupby
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import build_corpus
    from shiksha_vedanga.labels import said_before
    from shiksha_vedanga.sandhi import share_of_eights
    from shiksha_vedanga.text import load

    for hymn in ("1.4", "1.8", "1.28", "8.49"):
        mantras = list(load(os.environ["SHIKSHA_RV_CSV"], hymn=hymn))
        for m in mantras:
            done, _ = build_corpus.rows(m, share_of_eights(x.pada for x in mantras), {}, said_before())
            for patha, rows in groupby(done, key=lambda r: r["patha"]):
                rows, said = list(rows), service.say(patha, m.id)
                assert {n["id"] for n in said["notes"]} == {n for r in rows for n in r["notes"].split()}, (m.id, patha)
                assert {n["id"] for n in said["rules"]} == {n for r in rows for n in r["rules"].split()}, (m.id, patha)


def test_the_lone_iti_has_its_own_rule():
    said = service.say("pushpa-mala", pada=OSHADHI)
    assert [s["text"] for u in said["units"] for s in u if s["words"] == "iti"] == ["इति"] * 10
    assert "open:RV-SK-ITI-10" in [n["id"] for n in said["notes"]]
    found = service.check("pushpa-mala", said["text"].replace("। इति ॥", "। इति॑ ॥", 1), pada=OSHADHI)["findings"]
    assert "RV-SK-ITI-10" in [r["id"] for r in found[0]["rules"]]
