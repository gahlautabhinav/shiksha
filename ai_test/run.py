"""Test 4: ask the models. EVERY RUN USES THE OWNER'S LIMITS: start it only after the owner's go.

    py -3.10 ai_test/run.py <claude|codex|agy> --home <folder> [--exe <program>] [--calls N]

Goes on where it stopped: a question already answered is not asked again. Answers are only added
to ai_test/answers/<tool>.jsonl, never changed. --calls stops after that many new calls.
"""
import argparse
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS, SEED, TIMEOUT, TRIES = 3, 108, 1200, 3
MODELS = {"claude": "claude-opus-5-6", "codex": "gpt-6-luna", "agy": "gemini-helium-high"}
VERSIONS = {"claude": "2.1.357", "codex": "0.180.0", "agy": "1.6.3"}
SYSTEM = "You are answering a question from your own knowledge. You have no tools."
FROZEN = ["questions.jsonl", "rules.txt", "build.py", "score.py", "run.py", "README.md", "codex_off.txt"]
DENY = [f"{a}(*)" for a in ("read_file", "write_file", "read_url", "execute_url", "download_url", "command", "mcp")]


def command(tool, home, exe):
    """(command, environment, does the prompt go to standard input?)"""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("ANTHROPIC_", "CLAUDE", "OPENAI_", "GEMINI_", "GOOGLE_", "SHIKSHA_"))}
    if tool == "claude":
        return [exe or shutil.which("claude"), "-p", "--safe-mode", "--model", MODELS[tool], "--effort", "high", "--tools", "",
                "--strict-mcp-config", "--setting-sources", "", "--disable-slash-commands", "--no-session-persistence",
                "--no-chrome", "--system-prompt", SYSTEM, "--output-format", "stream-json", "--verbose"], env, True
    if tool == "codex":
        env["CODEX_HOME"] = str(home)  # a separate login, so that the owner's own instructions are not read
        system = home / "system.txt"
        system.write_text(SYSTEM, encoding="utf-8")
        off = [x for f in (HERE / "codex_off.txt").read_text(encoding="utf-8").split() for x in ("--disable", f)]
        no = [x for k in ("permissions_instructions", "environment_context", "apps_instructions", "collaboration_mode_instructions")
              for x in ("-c", f"include_{k}=false")]
        return [exe, "exec", "-m", MODELS[tool], "-c", 'model_reasoning_effort="high"', "-c", 'web_search="disabled"', "-c",
                f"model_instructions_file={json.dumps(str(system))}", "-c", "skills.include_instructions=false", *no, *off,
                "-s", "read-only", "--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--json", "-"], env, True
    env["USERPROFILE"] = env["HOME"] = str(home)  # an empty home, so that the owner's own instructions are not read
    env["AGY_CLI_DISABLE_AUTO_UPDATE"] = "1"
    settings = json.dumps({"permissions": {"deny": DENY}, "toolPermission": "strict"})
    return [exe or shutil.which("agy"), "--model", MODELS[tool], "--settings", settings, "--disable-slash-commands", "--no-server",
            "--output-format", "stream-json", "--print"], env, False


def read(tool, output):
    """(final text or None, model names seen, usage, was a tool used?)"""
    text, models, usage, used = None, set(), {}, False
    for line in output.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if not isinstance(e, dict):
            continue
        if tool == "claude":
            if e.get("type") == "assistant":
                used |= any(c.get("type") not in ("text", "thinking", "redacted_thinking") for c in e["message"].get("content", []))
            if e.get("type") == "result" and not e.get("is_error"):
                text, usage, models = e.get("result"), e.get("usage", {}), set(e.get("modelUsage", {}))
        elif tool == "codex":
            item = e.get("item") or {}
            if item.get("type") == "agent_message":
                text = item.get("text")
            elif item.get("type") not in (None, "reasoning", "error"):
                used = True
            usage = e.get("usage") or usage
            if e.get("type") == "turn.failed":
                return None, models, usage, used
        else:
            step = e.get("step_update") or {}
            used |= step.get("step_type") == "tool"
            used |= bool(step.get("subagent_info"))
            if (e.get("init") or {}).get("model"):
                models.add(e["init"]["model"])
            r = e.get("result") or {}
            if e.get("event") == "result" and r.get("status") == "SUCCESS":
                text, usage = r.get("response"), r.get("usage") or {}
    return text, models, usage, used


def main():
    p = argparse.ArgumentParser()
    p.add_argument("tool", choices=MODELS)
    p.add_argument("--home", required=True, type=Path)
    p.add_argument("--exe", help="the program of the fixed version, if it is not the installed one")
    p.add_argument("--calls", type=int, default=10**6)
    a = p.parse_args()
    if subprocess.run(["git", "status", "--porcelain", "--", *FROZEN], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip():
        sys.exit("The test is not committed as it stands. It has to be fixed before the first call.")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=HERE, capture_output=True, text=True, check=True).stdout.strip()
    a.home.mkdir(parents=True, exist_ok=True)
    run, env, by_input = command(a.tool, a.home.resolve(), a.exe)
    version = subprocess.run([run[0], "--version"], capture_output=True, text=True, env=env).stdout.strip()
    if VERSIONS[a.tool] not in version:
        sys.exit(f"{a.tool} is {version}, but the protocol says {VERSIONS[a.tool]}. Record the change in the protocol first.")
    questions = [json.loads(x) for x in (HERE / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    file = HERE / "answers" / f"{a.tool}.jsonl"
    file.parent.mkdir(exist_ok=True)
    done = {(x["id"], x["run"]) for x in map(json.loads, file.read_text(encoding="utf-8").splitlines())} if file.exists() else set()
    calls = 0
    for number in range(1, RUNS + 1):  # a whole round before the next one
        for q in random.Random(f"{SEED}-{number}").sample(questions, len(questions)):
            if (q["id"], number) in done:
                continue
            for attempt in range(1, TRIES + 1):
                if calls >= a.calls:
                    return print(f"{calls} calls made; stopped as asked")
                calls += 1
                began = time.time()
                with tempfile.TemporaryDirectory() as empty:
                    try:
                        r = subprocess.run(run if by_input else [*run, q["prompt"]], input=q["prompt"] if by_input else "", cwd=empty, env=env,
                                           capture_output=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
                        out, err = r.stdout, r.stderr
                    except subprocess.TimeoutExpired:
                        out, err = "", "timeout"
                text, models, usage, used = read(a.tool, out)
                if text is not None and not used:
                    break
                with open(file.with_suffix(".failed.log"), "a", encoding="utf-8") as f:  # local only
                    f.write(json.dumps({"id": q["id"], "run": number, "attempt": attempt, "out": out[-4000:], "err": err[-2000:]}, ensure_ascii=False) + "\n")
                if text is None and err != "timeout":  # a limit or a login, most likely: not the model's fault
                    sys.exit(f"No answer to {q['id']}, run {number}. See {file.with_suffix('.failed.log').name}. Nothing is counted; start again later.")
            row = {"id": q["id"], "run": number, "text": text or "", "used_tool": used, "tries": attempt, "seconds": round(time.time() - began),
                   "model": sorted(models) or [MODELS[a.tool]], "version": version, "usage": usage, "commit": commit,
                   "date": datetime.date.today().isoformat()}
            with open(file, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{a.tool} {len(done) + calls}: {q['id']} run {number}, {row['seconds']} s", flush=True)
    print("all runs are done")


if __name__ == "__main__":
    main()
