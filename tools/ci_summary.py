"""Say plainly which tests ran and which did not, from pytest's junit file.

    py -3.10 tools/ci_summary.py junit.xml

Exit code 1 if a test was skipped for any reason but the missing source text.
"""
import os
import sys
import xml.etree.ElementTree as ET


def summary(path):
    """(text, how many were skipped, those skipped for another reason)"""
    ran, failed, skipped = 0, 0, []
    for case in ET.parse(path).iter("testcase"):
        skip = case.find("skipped")
        if skip is not None:
            skipped.append((f"{case.get('classname')}::{case.get('name')}", skip.get("message", "")))
        else:
            ran += 1
            failed += case.find("failure") is not None or case.find("error") is not None
    unexpected = [s for s in skipped if "source text" not in s[1]]
    lines = [f"### {ran - failed} tests passed, {failed} failed, {len(skipped)} NOT RUN", ""]
    if skipped:
        lines += ["These tests did not run, so this result says nothing about them. They need the source text of the Ṛgveda, which is not in the repository:", ""]
        lines += [f"- `{name}`: {why}" for name, why in skipped]
        lines += ["", "They include the development scores. The hold-out and corpus figures are not computed again here either: they are read from the files in `docs/`."]
    return "\n".join(lines) + "\n", len(skipped), unexpected


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    text, count, unexpected = summary(sys.argv[1])
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(text)
    if count:
        print(f"::warning title={count} tests NOT RUN::They need the source text, which is not in the repository. See the summary.")
    if unexpected:
        sys.exit(f"Skipped for another reason: {unexpected}")
