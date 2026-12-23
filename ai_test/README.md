# Test 4: can AI models produce and correct the pāṭhas?

This is the protocol. It was written before any model was called. The design comes from `docs/preregistration.md`, test 4; its change log lists what changed.

## Questions

- **Produce, 25 items.** Every item is a pāṭha printed in Sātavaḷekar's Ṛgveda (1940), pp. 792-806. The model gets the padapāṭha, the saṃhitā and the name of the pāṭha, and writes the pāṭha with svara.
- **Correct, 16 items,** drawn from the 25 by script (seed 108). The model gets the pāṭha and has to find one mistake: 4 of order, 4 of letters, 4 of svara, and 4 texts with none.
- **Two conditions.** *Plain*: the question alone. *Rules*: the same question with the order of the words and the joining rules (`rules.txt`) added. Nothing else differs.
- That makes 82 questions, each asked 3 times of each tool: 246 runs a tool, 738 in all. They are in `questions.jsonl`, with the answers, made by `build.py`.

## Models

| Tool | Version | Model | Effort |
|---|---|---|---|
| `claude` | 2.1.357 | `claude-opus-5-6` | high |
| `codex` | 0.180.0 | `gpt-6-luna` | high |
| `agy` | 1.6.3 | `gemini-helium-high` | high |

These are **not** all the strongest models. For `claude`, the owner chose Claude Opus 5.6 over the stronger and dearer Claude Fable 5.2, to spare the limits of the plan (2026-12-23, before any call). For `codex`, the owner's account is offered only `gpt-6-luna` and an older model, not OpenAI's strongest. For `agy`, Gemini Helium was taken as the stronger of the two families offered, from published comparisons, and at high effort, though xhigh is offered. So the results are about these models and settings, not about the best that each company has. If a model or version has to change, the change is written here, with its date, before the next call.

## How the runs are made

- `run.py` asks one question in one new session, in an empty folder, and keeps the raw answer. Runs go round by round, in an order fixed by the seed.
- **No tools, web or files.** `claude`: all tools off, and the owner's settings and instructions not loaded. `codex`: its optional features and web search off, a read-only sandbox, and a separate login folder without the owner's instructions. `agy`: an empty home folder, and file, web page, command and MCP access denied. Its web search has no documented switch. It runs from a copy with updates turned off, because it had updated itself from 1.6.2 to 1.6.3 on 2026-12-23, before the first call.
- Every run's log is searched for tool use. A run that used a tool is thrown away and asked again, up to 3 tries; after that it counts as wrong. The number is reported.
- A run over 20 minutes is stopped and tried again, up to 3 tries; after that it counts as wrong. A run that fails because of a limit, the login or the network is not counted and is asked again later.
- After the first 10 calls of each tool the run stops, to report the usage. The answers are not scored at that point.
- Nothing in this folder but the answers and results changes after the first call. `run.py` refuses to start if these files are not committed.

## Scoring

By `score.py`, never by hand. The answer is what stands between `<answer>` and `</answer>`; without them the run counts as wrong.

- **Main score:** plain *produce*, letters and svara: how many of the 25 items are completely right in at least 2 of 3 runs.
- **Also for produce:** letters right; order right; steps right; the same with the rules given. "Order right" is a rough measure: no stretch of three or more letters in a row is missing, added or different. An answer that is right for another printed kind of the same pāṭha (mālā, ghana) counts as wrong and is also counted separately.
- **For correct:** right line; wrong word found; right correction; and how many clean texts were not cleared.
- Spaces, commas and ऽ are not looked at, nor whether a pause is । or ॥. ं and the matching nasal are the same, and so are final म् and ं at a pause.
- Where the page has a slip listed in `docs/rules.md`, the printed and the corrected form both count as right. Fourteen steps that are not on the page (13 in one ratha, 1 in a puṣpa-mālā) must be there, but how they are written is not scored.
- Results are given as counts, for all runs. There is no test of significance.

## Limits

- **The printed answers are online** and may be in the models' training data. A high score would not prove that a model knows the rules.
- **The set is small,** and narrow: 21 of the 25 items are one mantra, RV 10.97.22. The results say nothing about the Ṛgveda as a whole.
- The project that built the engine also made the test, and the engine was itself written with Claude Opus 5.6, one of the models tested.
- The typed pages were checked by AI proofreaders. The owner has not read them all.
- The rules given are this project's reading of its sources, approved as such by the owner (2026-12-23). Rule 7 (न् before त् in a reversed join) rests on one pair of words, which is in the test itself.
- In the plain condition a name such as "the first of its two kinds" may not tell a model which pattern is meant.
- The tools add their own hidden instructions, and "high" effort does not mean the same in each. This compares tools as they are, not bare models.
