"""Write the paper: paper/paper.template.html, filled with computed numbers, to paper/shiksha.pdf.

    py -3.10 tools/paper.py <corpus folder> <built site folder> [--figures]

Needs Google Chrome and `pip install playwright`. --figures also draws the pictures again from the site.
"""
import functools
import http.server
import json
import re
import sys
import threading
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests"), str(ROOT / "ai_test")]

import readme
from build_site import PATHAS, table
from shiksha_vedanga.exam import exceptions_used
from shiksha_vedanga.labels import rule_texts

PAPER = ROOT / "paper"
SVARA = re.compile("[\u0951-\u0954\u1cd0-\u1cff\ua8e0-\ua8f1]")
NAMES = {
    "agni": ("अग्नि", "अग्ने", "अग्नय", "अग्नौ", "अग्ना"), "indra": ("इन्द्र",), "soma": ("सोम",), "indu": ("इन्दु", "इन्दो", "इन्दव"),
    "pavamana": ("पवमान",), "marut": ("मरुत",),
}
REFRAINS = {
    1: "विद्याम इषम् वृजनम् जीरऽदानुम्", 2: "बृहत् वदेम विदथे सुऽवीराः", 3: "शुनम् हुवेम मघवानम् इन्द्रम्",
    4: "धिया स्याम रथ्यः सदाऽसाः", 5: "उत एधि पृत्ऽसु नः", 6: "तरेम ता तरेम तव", 7: "यूयम् पात स्वस्तिऽभिः सदा नः",
}


FIRST = {  # ratha is missing: the halves of 1.1.1 are unequal
    "saṃhitā": "samhita", "pada": "pada", "krama": "krama", "jaṭā": "jata", "mālā": "mala", "śikhā": "shikha",
    "rekhā": "rekha", "dhvaja": "dhvaja", "daṇḍa": "danda", "ghana": "ghana",
}


def mandalas(corpus, site):
    s = defaultdict(Counter)
    for r in table(corpus / "samhita.tsv.gz"):
        m = s[int(r["mantra"].split(".")[0])]
        m.update(halves=1, joins=int(r["joins"]), good=int(r["joins_matching_samhita"]), same="samhita-differs" not in r["notes"])
    named, said, forms = defaultdict(set), defaultdict(set), defaultdict(set)
    for r in table(corpus / "pada.tsv.gz"):
        a, b, _ = map(int, r["mantra"].split("."))
        words = SVARA.sub("", r["text"]).split(" । ")
        for w in words:
            forms[w].add(a)
            for name, starts in NAMES.items():
                if w.startswith(starts):
                    named[a, name].add(b)
        if a in REFRAINS and f" {REFRAINS[a]} " in f" {' '.join(words)} ":
            said[a].add(b)
    data = json.loads((site / "data/map.json").read_text(encoding="utf-8"))
    home = [int(h.split(".")[0]) for h, _ in data["hymns"]]
    for (_, sizes), a in zip(data["hymns"], home):
        s[a].update(hymns=1, mantras=len(sizes), words=sum(sizes))
    for a, b, _ in data["links"]:
        if home[a] == home[b]:
            s[home[a]]["within"] += 1
        else:
            s[home[a]]["outside"] += 1
            s[home[b]]["outside"] += 1
    for a in s:
        s[a]["refrain"] = len(said[a])
        s[a]["own"] = sum(f == {a} for f in forms.values())
        for name in NAMES:
            s[a][name] = len(named[a, name])
    return s


def first(corpus, pathas):
    """RV 1.1.1 whole, one table row for each path that the corpus has for it."""
    out = []
    for name, key in pathas.items():
        text = [r["text"] + ("\u00a0॥" if i else "\u00a0।") for i, r in enumerate(x for x in table(corpus / f"{key}.tsv.gz") if x["mantra"] == "1.1.1")]
        if len(text) == 1:
            text = [text[0][:-1] + "॥"]
        text = [re.sub(" (?=[।॥])", "\u00a0", t) for t in text]  # no line may begin with a bar
        out.append(f"<tr><td>{name}<td lang=sa>" + "<br>".join(text))
    return "\n".join(out)


def reversed_share(corpus):
    """Share of neighbouring pairs of different words (svara ignored) that also stand in the opposite order somewhere."""
    pairs = []
    for r in table(corpus / "pada.tsv.gz"):
        words = SVARA.sub("", r["text"]).split(" । ")
        pairs += [p for p in zip(words, words[1:]) if p[0] != p[1]]
    known = set(pairs)
    return f"{100 * sum((b, a) in known for a, b in pairs) / len(pairs):.1f}%"


def mandala_rows(s):
    total = sum(s.values(), Counter())
    lines = []
    for a, m in [*sorted(s.items()), ("All", total)]:
        sign = "†" if a in (4, 8) else ""
        outside = m["outside"] // 2 if a == "All" else m["outside"]
        cells = [f"{m[k]:,}" for k in ("hymns", "mantras", "halves", "words")] + [
            f"{m['words'] / m['mantras']:.1f}", readme.percent(m["good"], m["joins"]), readme.percent(m["same"], m["halves"]),
            f"{m['within']:,}", f"{outside:,}"]
        lines.append(f"<tr{' class=sum' if a == 'All' else ''}><td>{a}{sign}" + "".join(f"<td>{c}" for c in cells))
    return "\n".join(lines)


def mandala_notes(s):
    """One paragraph for each maṇḍala. The asserts hold every "largest" and "fewest" in the wording."""
    of = lambda a, name: f"{s[a][name]} of {s[a]['hymns']} hymns"
    size = lambda a: f"{s[a]['words'] / s[a]['hymns']:.0f}"
    sa = lambda a: f"<span lang=sa>{REFRAINS[a]}</span>"
    share = lambda k, by: lambda a: s[a][k] / s[a][by]
    assert all(max(s, key=share(k, "hymns")) == 9 for k in ("pavamana", "indu", "soma", "indra"))
    assert max(s, key=share("agni", "hymns")) == 3 and min(s, key=share("agni", "hymns")) == 9
    assert max(s, key=lambda a: s[a]["words"]) == 1 and max(s, key=lambda a: s[a]["within"]) == 7 and max(s, key=lambda a: s[a]["own"]) == 10
    assert min(s, key=share("good", "joins")) == 4 and max(s, key=share("good", "joins")) == 7 and min(s, key=lambda a: s[a]["hymns"]) == 2
    assert max(s, key=share("words", "mantras")) == 2 and max(s, key=share("words", "hymns")) == 8 and s[1]["hymns"] == s[10]["hymns"]
    notes = {
        1: f"Hymns of many seers. It is the largest by words ({s[1]['words']:,}) and has as many hymns as maṇḍala 10. Indra is named in {of(1, 'indra')} and Agni in {s[1]['agni']}. The phrase {sa(1)} is shared by {s[1]['refrain']} hymns.",
        2: f"Attributed to Gṛtsamada. It has the fewest hymns but the longest mantras, {s[2]['words'] / s[2]['mantras']:.1f} words on average. {sa(2)} occurs in {of(2, 'refrain')}.",
        3: f"Attributed to Viśvāmitra. Agni is named in {of(3, 'agni')}, the largest share of any maṇḍala. The call to Indra {sa(3)} is shared by {s[3]['refrain']} hymns.",
        4: f"Attributed to Vāmadeva; hold-out. It has the lowest agreement with the saṃhitā, {readme.percent(s[4]['good'], s[4]['joins'])} of joins. No typing slip has been corrected in its source text, because corrections were sought in the development part. {sa(4)} occurs in {s[4]['refrain']} hymns.",
        5: f"Attributed to Atri and his family. Its hymns are short, {size(5)} words on average. The Maruts are named in {of(5, 'marut')}. The phrase {sa(5)} is shared by only {s[5]['refrain']} hymns.",
        6: f"Attributed to Bharadvāja and his family. Indra is named in {of(6, 'indra')}. It has few links of its own: {sa(6)} is shared by {s[6]['refrain']} hymns.",
        7: f"Attributed to Vasiṣṭha. {sa(7)} occurs in {of(7, 'refrain')}, and this one refrain accounts for nearly all of the {s[7]['within']:,} links inside the maṇḍala. It also has the best agreement, {readme.percent(s[7]['good'], s[7]['joins'])} of joins.",
        8: f"Attributed largely to the Kaṇvas; hold-out. Its mantras are short, {s[8]['words'] / s[8]['mantras']:.1f} words, but its hymns are the longest, {size(8)} words. Indra is named in {of(8, 'indra')}.",
        9: f"The hymns to Soma as it is purified. पवमान is found in {of(9, 'pavamana')} and forms of इन्दु in {s[9]['indu']}. Agni is named in only {s[9]['agni']}, the smallest share of any maṇḍala. Indra is named in {s[9]['indra']}, the largest share.",
        10: f"Hymns of many seers. It has the most word forms found in no other maṇḍala, {s[10]['own']:,}. Indra is named in {of(10, 'indra')} and Agni in {s[10]['agni']}. It has {s[10]['outside']:,} links to other maṇḍalas and only {s[10]['within']} inside.",
    }
    assert 0.9 * s[7]["within"] < s[7]["refrain"] * (s[7]["refrain"] - 1) / 2 <= s[7]["within"]
    return "\n".join(f"<p><b>Maṇḍala {a}.</b> {text}</p>" for a, text in notes.items())


def cite(text):
    refs = dict(line.split("\t") for line in (PAPER / "refs.tsv").read_text(encoding="utf-8").splitlines())
    order = []

    def number(m):
        keys = [k.strip() for k in m[1].split(",")]
        order.extend(k for k in keys if k not in order)
        return "[" + ", ".join(map(str, sorted(order.index(k) + 1 for k in keys))) + "]"

    text = re.sub(r"\[\[(.+?)\]\]", number, text)
    assert set(order) == set(refs), set(refs) ^ set(order)
    return text.replace("{{refs}}", "<ol class=refs>" + "".join(f"<li>{refs[k]}</li>" for k in order) + "</ol>")


def fill(corpus, site):
    s, exam, ai = mandalas(corpus, site), readme.exam(), readme.ai()
    lines = [[c.strip() for c in x.strip("|").split("|")] for x in ai["table"].splitlines()]
    values = {
        **exam, "print": readme.printed(), "corpus": readme.corpus(), "ai": ai, "rules": len(rule_texts()), "exceptions": f"{exceptions_used():,}",
        "hymns": f"{sum(m['hymns'] for m in s.values()):,}",
        "questions": len((ROOT / "ai_test/questions.jsonl").read_text(encoding="utf-8").splitlines()),
        "rows": f"{round(sum(1 for p in PATHAS for _ in table(corpus / f'{p}.tsv.gz')), -3):,}",
        "jata1": next(table(corpus / "jata.tsv.gz"))["text"].split(" ॥ ")[0],
        "first3": first(corpus, {k: v for k, v in FIRST.items() if v in ("samhita", "pada", "jata")}), "first": first(corpus, FIRST),
        "reversed": reversed_share(corpus), "mandala_rows": mandala_rows(s), "mandala_notes": mandala_notes(s),
        "ai_table": "<table><tr>" + "".join(f"<th>{c}" for c in lines[0]) + "".join("<tr>" + "".join(f"<td>{c}" for c in x) for x in lines[2:]) + "</table>",
    }
    assert exam["verdict"]["all"].startswith("All four")  # the abstract says so

    def value(m):
        v = values
        for key in m[1].split("."):
            v = v[key]
        return str(v)

    text = cite((PAPER / "paper.template.html").read_text(encoding="utf-8"))
    return re.sub(r"\{\{([\w.]+)\}\}", value, text)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def figures(browser, site):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(site)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = browser.new_page(viewport={"width": 1150, "height": 1000}, device_scale_factor=2, reduced_motion="reduce")
    for name, word in (("fig1", ""), ("fig2a", "अग्नि"), ("fig2b", "इन्दु")):
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_timeout(2500)
        if word:
            page.fill("#q", word)
            page.click("#find button")
            page.wait_for_function("document.getElementById('said').textContent.includes('lit')")
        page.add_style_tag(content="header, footer, #strip { display: none !important }")
        page.wait_for_timeout(700)
        page.screenshot(path=PAPER / f"{name}.jpg", type="jpeg", quality=88, clip={"x": 125, "y": 0, "width": 900, "height": 900})


def main(corpus, site, *flags):
    from playwright.sync_api import sync_playwright

    html = PAPER / "paper.html"
    html.write_text(fill(Path(corpus), Path(site)), encoding="utf-8", newline="\n")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--ignore-gpu-blocklist"])
        if "--figures" in flags:
            figures(browser, Path(site).resolve())
        page = browser.new_page()
        page.goto(html.as_uri())
        page.evaluate("document.fonts.ready")
        page.pdf(path=PAPER / "shiksha.pdf", prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template="<span></span>",
                 footer_template="<div style='width:100%;text-align:center;font:8pt serif'><span class=pageNumber></span></div>")
        browser.close()


if __name__ == "__main__":
    main(*sys.argv[1:])
