"""Test 4: score the raw answers. Calls no model.

    py -3.10 ai_test/score.py        reads ai_test/answers/*.jsonl, writes ai_test/results.txt and results.tsv
"""
import csv
import itertools
import json
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from shiksha_vedanga.check import compare, tidy
from shiksha_vedanga.exam import _split
from shiksha_vedanga.recite import Part

SIBLINGS = {"mala": "pushpa-mala", "pushpa-mala": "mala", "ghana": "ghana-first", "ghana-first": "ghana"}


def final(text):
    """What stands between the last <answer> and </answer>, or None."""
    found = re.findall(r"<answer>(.*?)</answer>", text or "", re.S)
    return found[-1].strip() if found else None


def _letters(text):
    return [u[0] for u in _split(tidy(text))]


def same_order(wanted, given):
    """Are the same words said in the same order, whatever the sandhi? A rough measure: no stretch
    of three or more letters in a row is missing, added or different."""
    a, b = (["M" if x in "NYRnm~" else x for x in _letters(t)] for t in (wanted, given))
    steps = SequenceMatcher(None, a, b, False).get_opcodes()
    return all(tag == "equal" or max(j - i, l - k) < 3 for tag, i, j, k, l in steps)


def produce(answer, given):
    """{svara, letters, order: right or not; steps: how many are right; of: how many there are}"""
    texts = [t for u in answer["units"] for t in u]
    silent = set(answer["not_on_page"])  # these steps must be said, but no print shows how
    out = {"svara": False, "letters": False, "order": False, "steps": 0, "of": len(texts) - len(silent)}
    if not given or not _split(tidy(given)):
        return out
    slips = answer["printed"].items()
    for use in itertools.product((False, True), repeat=len(slips)):  # the page as printed counts too
        told = {int(k): t for (k, t), u in zip(slips, use) if u}
        flat = [told.get(k, t) for k, t in enumerate(texts)]
        report = compare([[Part((k + 1,), t, ()) for k, t in enumerate(flat)]], given)
        whole = report.first == 0 and report.last == report.total - 1
        errors = [f for f in report.errors if f.part - 1 not in silent]
        bad = {f.part - 1 for f in errors}
        steps = sum(k not in silent and k not in bad and report.first <= k <= report.last for k in range(len(flat)))
        out["svara"] |= whole and not errors
        out["letters"] |= whole and all(f.kind == "svara" for f in errors)
        out["order"] |= same_order(" । ".join(flat), given)
        out["steps"] = max(out["steps"], steps)
    out["order"] |= out["letters"]
    return out


def correct(answer, given):
    """{line, found, right}: the line named, the wrong word found, the correction right. For a clean text, right means "none"."""
    none = given is not None and given.strip().lower().strip(". ") == "none"
    if answer["kind"] == "none":
        return {"line": none, "found": none, "right": none}
    out = {"line": False, "found": False, "right": False}
    cells = [c.strip() for c in (given or "").replace("।", " ").split("|")]
    number = re.fullmatch(r"(?:line\s*)?(\d+)\.?", cells[0].lower())
    if len(cells) != 3 or not number or int(number[1]) != answer["line"]:
        return out
    out["line"] = True
    text = tidy(answer["wrong"])
    at = []
    line, quoted = _split(text, at), _split(tidy(cells[1]))
    right = _split(tidy(answer["right"]))
    low = next((i for i, (x, y) in enumerate(zip(line, right)) if x != y), min(len(line), len(right)))
    tail = next((i for i, (x, y) in enumerate(zip(line[::-1], right[::-1])) if x != y), 0)
    high = max(len(line) - tail, low + 1)  # units low to high of the line are changed
    n = len(quoted)
    for i in range(len(line) - n + 1 if n else 0):
        if [u[0] for u in line[i : i + n]] != [u[0] for u in quoted]:
            continue
        if i > high or i + n < low:  # one unit of room, for a sign that was left out
            continue
        out["found"] = True
        end = at[i + n] if i + n < len(at) else len(text)
        fixed = text[: at[i]] + cells[2] + " " + text[end:]
        if _split(tidy(cells[2])) and not compare([[Part((1,), answer["right"], ())]], fixed).errors:
            out["right"] = True
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    asked = {q["id"]: q for q in map(json.loads, (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines())}
    rows, lines = [], []
    for file in sorted((HERE / "answers").glob("*.jsonl")):
        first = {}
        for a in map(json.loads, file.read_text(encoding="utf-8").splitlines()):
            first.setdefault(a["id"], a)  # the first recorded run of each question, never a chosen one
        if set(first) != set(asked):
            lines.append(f"{file.stem}: {len(first)} of {len(asked)} questions answered, so not scored yet")
            continue
        for a in first.values():
            q = asked[a["id"]]
            given = None if a["used_tool"] else final(a["text"])
            s = produce(q["answer"], given) if q["task"] == "produce" else correct(q["answer"], given)
            sibling = asked.get(a["id"].removesuffix(q["patha"]) + SIBLINGS.get(q["patha"], "-"))
            s["other_kind"] = bool(q["task"] == "produce" and sibling and produce(sibling["answer"], given)["svara"])
            rows.append({"tool": file.stem, "run": a["run"], "task": q["task"], "condition": q["condition"], "item": q["item"],
                         "kind": q["answer"].get("kind", ""), "answered": given is not None, "used_tool": a["used_tool"], **s})
    columns = "tool run task condition item kind answered used_tool svara letters order steps of other_kind line found right".split()
    with open(HERE / "results.tsv", "w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, columns, delimiter="\t", lineterminator="\n", restval="")
        out.writeheader()
        out.writerows(rows)
    for tool in sorted({r["tool"] for r in rows}):
        lines += [tool]
        for condition in ("plain", "rules"):
            mine = [r for r in rows if (r["tool"], r["condition"]) == (tool, condition)]
            made = [r for r in mine if r["task"] == "produce"]
            total = Counter()
            wins = {k: defaultdict(int) for k in ("svara", "letters", "order")}
            for r in made:
                total.update(steps=r["steps"], of=r["of"], other=r["other_kind"])
                for k in wins:
                    wins[k][r["item"]] += r[k]
            good = {k: sum(w.values()) for k, w in wins.items()}
            star = "  <- main score" if condition == "plain" else ""
            lines.append(f"  produce, {condition}: one run each, of 25: letters and svara {good['svara']}{star}; letters {good['letters']}; "
                         f"order {good['order']}. Steps right {total['steps']} of {total['of']}. "
                         f"Another kind of the pāṭha given: {total['other']}")
            fixed = [r for r in mine if r["task"] == "correct"]
            bad, clean = ([r for r in fixed if (r["kind"] == "none") == c] for c in (False, True))
            lines.append(f"  correct, {condition}: of {len(bad)} texts with a mistake: line {sum(r['line'] for r in bad)}, word {sum(r['found'] for r in bad)}, "
                         f"correction {sum(r['right'] for r in bad)}. Not cleared as right: {sum(not r['right'] for r in clean)} of {len(clean)} clean texts")
        mine = [r for r in rows if r["tool"] == tool]
        lines.append(f"  questions {len(mine)}, one run each, rough counts; no answer in the asked form {sum(not r['answered'] for r in mine)}; used a tool {sum(r['used_tool'] for r in mine)}")
    (HERE / "results.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
