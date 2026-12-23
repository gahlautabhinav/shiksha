"""Command line: py -m shiksha_vedanga say | check | rule | page | mcp"""
import argparse
import json
import sys
from pathlib import Path

from . import service
from .labels import rule_texts

KIND = {"letters": "letters", "svara": "svara", "missing": "missing", "extra": "extra", "other-reading": "other reading, not an error"}


def _show_notes(result, file=None):
    for n in result["notes"]:
        print(f"Note: {n['note']}", file=file)


def main(argv=None):
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="shiksha_vedanga", description="Say or check a pāṭha of the Ṛgveda by cited rules.")
    sub = p.add_subparsers(dest="command", required=True)
    for name, text in (("say", "write out a pāṭha"), ("check", "find what is wrong in a pāṭha (exit code 1 if something is)")):
        c = sub.add_parser(name, help=text)
        c.add_argument("patha", choices=service.KINDS, metavar="patha", help=", ".join(service.KINDS))
        c.add_argument("--mantra", default="", help="such as 1.1.1; needs SHIKSHA_RV_CSV")
        c.add_argument("--pada", default="", help="the padapāṭha, । between words and ॥ after each half-verse")
        c.add_argument("--padas", default="", help="words in each pāda, such as 3,3,3, for ratha of 3 or 4 wheels")
        c.add_argument("--json", action="store_true")
        if name == "check":
            c.add_argument("file", help="a UTF-8 text file with the pāṭha, or - for standard input; lines starting with # are skipped; । ॥ or a new line between steps")
    r = sub.add_parser("rule", help="what a rule id means")
    r.add_argument("id")
    g = sub.add_parser("page", help="open the checker as a page on this computer only")
    g.add_argument("--port", type=int, default=8108)
    sub.add_parser("mcp", help="serve AI tools over standard input and output")
    a = p.parse_args(argv)

    if a.command == "rule":
        if a.id not in rule_texts():
            p.error(f"no rule {a.id}")
        print("\n".join(rule_texts()[a.id]))
        return 0
    if a.command == "page":
        from .page import serve

        return serve(a.port)
    if a.command == "mcp":
        from .mcp_server import server

        return server.run()
    try:
        padas = [int(x) for x in a.padas.split(",")] if a.padas else ()
        if a.command == "say":
            result = service.say(a.patha, a.mantra, a.pada, padas)
        else:
            text = sys.stdin.read() if a.file == "-" else Path(a.file).read_text(encoding="utf-8-sig")
            result = service.check(a.patha, text, a.mantra, a.pada, padas)
    except (ValueError, OSError) as error:
        p.error(str(error))
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    elif a.command == "say":
        print(f"# {result['label']}")  # goes with the text into a file; check skips it
        for u in result["units"]:
            print(" । ".join(s["text"] for s in u) + " ॥")
        _show_notes(result, sys.stderr)
    else:
        print(f"{result['errors']} differences from {result['compared_with']}. The text covers {result['covers']}.")
        for f in result["findings"]:
            words = ", ".join(f"{w['number']} {w['word']}" for w in f["words"])
            print(f"\n{KIND[f['kind']]}: unit {f['unit']}, step {f['step']}, word {words or '-'}")
            print(f"  given:    {f['given'] or '(nothing)'}\n  expected: {f['expected'] or '(nothing)'}   in: {f['expected_step']}")
            for x in f["rules"]:
                print(f"  {x['id']}: {x['rule']} [{x['source']}]")
        print(f"\n{result['label']}")
        _show_notes(result)
    return 0 if a.command == "say" or result["agrees"] else 1


if __name__ == "__main__":
    sys.exit(main())
