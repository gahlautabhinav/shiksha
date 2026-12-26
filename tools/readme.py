"""Write README.md from tools/README.template.md. Every result in it is read or computed here.

    py -3.10 tools/readme.py            writes README.md
    py -3.10 tools/readme.py --check    exit code 1 if README.md is out of date
"""
import contextlib
import csv
import io
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(ROOT / "ai_test")]
FOUR = ("join_letters", "join_svara", "half_letters", "half_svara")
# The only places where a digit may be typed into the template: names, places in texts, versions. Results may not.
ALLOWED = (
    "Version 1 covers",
    "pp. 792-806 of", "Aundh, 1940)", "`tests/data/satavalekar_1940/`", "(4 and 8)", "11 pāṭhas", "11 ways", "RPr 2.78", "RV 5.2.7, 9.86.42 and 10.64.3", "Python 3.10", "PYTHONUTF8=1", "`4=4`",
    "`--mantra 1.1.1`", "Sonnet 5.6", "CC BY 4.0", "CC BY-NC-SA 4.0",
)


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def percent(a, b):
    return f"{100 * a / b:.2f}%"


def scores(text):
    """{name: percent} from a report of the exam."""
    return {k: percent(int(a), int(b)) for k, a, b in re.findall(r"^(\w+) +(\d+) / (\d+)", text, re.M)}


def exam():
    import test_sandhi

    parts = re.split(r"^without .*\n", read("docs/holdout.txt"), flags=re.M)
    out = {"holdout": scores(parts[0]), "bare": scores(parts[2]), "post": scores(read("docs/post_holdout.txt"))}
    for name, n in (("fixed", test_sandhi.SCORES), ("dev", test_sandhi.SCORES | test_sandhi.AS_TYPED)):
        out[name] = {k: percent(n[k], n["joins" if k.startswith("join") else "halves"]) for k in FOUR}
    log = read("docs/preregistration.md")
    targets = [re.search(rf"^\| {row} \| (\d+%) \| (\d+%) \|", log, re.M).groups() for row in ("Joins", "Half-verses")]
    out["target"] = dict(zip(FOUR, sum(targets, ())))
    guess = re.search(r"\*\*Estimate, not a score,\*\*.*?joins ([\d.]+%).*?and ([\d.]+%) with svara.*?half-verses ([\d.]+%).*?and ([\d.]+%)", log)
    out["estimate"] = dict(zip(FOUR, guess.groups()))
    number = lambda x: float(x.rstrip("%"))
    met = {k: number(out["holdout"][k]) >= number(out["target"][k]) for k in FOUR}
    out["verdict"] = {k: "met" if ok else "missed" for k, ok in met.items()}
    missed = sum(not ok for ok in met.values())
    out["verdict"]["all"] = "All four targets were missed." if missed == 4 else f"{missed} of the 4 targets were missed."
    kinds = Counter(r["class"] for r in csv.DictReader(io.StringIO(read("docs/holdout_sample.tsv")), delimiter="\t"))
    out["sample"] = {"all": sum(kinds.values()), "slips": kinds["suspected typing slip"]}
    return out


def printed():
    import test_print

    ok = [row[-1] for row in test_print.compared()]
    owner = sum(v == "owner" for v in test_print.SLIPS.values())
    return {"raw": sum(ok), "all": len(ok), "slips": len(ok) - sum(ok), "owner": owner, "page": len(test_print.SLIPS) - owner}


def corpus():
    levels, notes = {}, {}
    text = read("docs/corpus.txt")
    for part, table in zip((levels, notes), text.split("Rows with each note:")):
        lines = [x.split("\t") for x in table.splitlines() if "\t" in x]
        part.update({x[0]: dict(zip(lines[0][1:], map(int, x[1:]))) for x in lines[1:]})
    comma = lambda n: f"{n:,}"
    return {
        "mantras": comma(int(re.search(r"Mantras read: (\d+)", text)[1])),
        "halves": comma(sum(v for k, v in levels["samhita"].items() if k != "not established")),
        "no_ratha": comma(levels["ratha"]["not established"]),
        "samhita_pass": comma(levels["samhita"]["rebuild-pass"] + levels["samhita"]["printed"]),
        "krama_rows": comma(sum(levels["krama"].values())),
        "krama_generated": comma(levels["krama"]["generated"]),
        "samaya": comma(notes["krama"]["open:RV-SK-KRM-06"]),
        "longer": comma(notes["ghana"]["open:longer-units"]),
        "differs": comma(notes["samhita"]["samhita-differs"]),
    }


def ai():
    import score

    from shiksha_vedanga.check import compare
    from shiksha_vedanga.recite import Part
    from shiksha_vedanga.text import phonemes

    rows = list(csv.DictReader(io.StringIO(read("ai_test/results.tsv")), delimiter="\t"))
    asked = {q["id"]: q for q in map(json.loads, read("ai_test/questions.jsonl").splitlines())}
    names = {"claude": "Claude Sonnet 5.6, medium", "agy": "Gemini Helium, high"}
    table = ["| Model | Task | Question alone | With the word order and joining rules given |", "|---|---|---|---|"]

    def count(tool, task, column, clean=None):
        cells = []
        for condition in ("plain", "rules"):
            r = [r for r in rows if (r["tool"], r["task"], r["condition"]) == (tool, task, condition) and clean in (None, r["kind"] == "none")]
            cells.append(f"{sum(x[column] == 'True' for x in r)} of {len(r)}")
        return " | ".join(cells)

    items = {q["item"] for q in asked.values() if q["task"] == "produce"}
    out = {"items": len(items), "one_mantra": sum(i.startswith("10.97.22") for i in items)}
    for t in names:
        if sum(r["tool"] == t for r in rows) != len(asked):
            sys.exit(f"{t}: not every question is answered, so it cannot be reported")
        table += [f"| {names[t]} | Write the pāṭha, all letters and svara right | {count(t, 'produce', 'svara')} |",
                  f"| {names[t]} | Find and correct one planted mistake | {count(t, 'correct', 'right', False)} |",
                  f"| {names[t]} | Clear a text that has no mistake | {count(t, 'correct', 'right', True)} |"]
        only = Counter()  # what the wrong answers differ in
        for a in map(json.loads, read(f"ai_test/answers/{t}.jsonl").splitlines()):
            q = asked[a["id"]]
            given = score.final(a["text"])
            if q["task"] != "produce":
                continue
            if score.produce(q["answer"], given)["svara"]:
                only[q["condition"], "right"] += 1
                if q["condition"] == "plain" and q["patha"].split("-")[0] not in ("krama", "jata", "shikha", "ghana"):
                    sys.exit(f"{a['id']} is right: the sentence in the README about which pāṭhas were right no longer holds")
                continue
            steps = [t for u in q["answer"]["units"] for t in u]
            errors = compare([[Part((k + 1,), t, ()) for k, t in enumerate(steps)]], given).errors
            only[q["condition"], "wrong"] += 1
            only[q["condition"], "nt"] += all("rAjaMst" in phonemes(steps[e.part - 1]) and e.expected.startswith("स्त") and e.given.startswith("त") for e in errors)
            only[q["condition"], "iti"] += all(steps[e.part - 1] == "इति" and e.given == "ति॑" for e in errors)
        out[t] = {
            "plain": only["plain", "right"], "nt": only["plain", "nt"], "iti": only["rules", "iti"],
            "plain_wrong": only["plain", "wrong"], "rules_wrong": only["rules", "wrong"],
            "other": sum(r["other_kind"] == "True" for r in rows if (r["tool"], r["condition"]) == (t, "plain")),
        }
    return out | {"table": "\n".join(table)}


def example(template):
    """What the Python example in the README prints."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(re.search(r"```python\n(.*?)```", template, re.S)[1], {})
    return out.getvalue().rstrip("\n")


def make():
    template = read("tools/README.template.md")
    bare = re.sub(r"```.*?```|\{\{.*?\}\}|\]\([^)]*\)", "", template, flags=re.S)
    for phrase in ALLOWED:
        bare = bare.replace(phrase, "")
    stray = [line for line in bare.splitlines() if re.search(r"\d", line)]
    if stray:
        sys.exit("Numbers typed into the template. Results have to be computed in tools/readme.py:\n" + "\n".join(stray))
    values = {**exam(), "print": printed(), "corpus": corpus(), "ai": ai(), "example": example(template)}

    def fill(m):
        value = values
        for key in m[1].split("."):
            value = value[key]
        return str(value)

    text = re.sub(r"\{\{([\w.]+)\}\}", fill, template)
    return re.sub(r"\n{3,}", "\n\n", text)


def main():
    text = make()
    if "--check" in sys.argv:
        if read("README.md") != text:
            sys.exit("README.md is out of date. Run: python tools/readme.py")
        return print("README.md is up to date")
    (ROOT / "README.md").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
