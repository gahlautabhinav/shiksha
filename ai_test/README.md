# Test 4: can AI models produce and correct the pāṭhas?

This is the protocol. It was written before any model was called. The design comes from `docs/preregistration.md`, test 4; its change log lists what changed.

## Questions

- **Produce, 25 items.** Every item is a pāṭha printed in Sātavaḷekar's Ṛgveda (1940), pp. 792-806. The model gets the padapāṭha, the saṃhitā and the name of the pāṭha, and writes the pāṭha with svara.
- **Correct, 16 items,** drawn from the 25 by script (seed 108). The model gets the pāṭha and has to find one mistake: 4 of order, 4 of letters, 4 of svara, and 4 texts with none.
- **Two conditions.** *Plain*: the question alone. *Rules*: the same question with the order of the words and the joining rules (`rules.txt`) added. Nothing else differs.
- That makes 82 questions, each asked once of each tool: **one run each, rough counts.** That is 164 runs in all. They are in `questions.jsonl`, with the answers, made by `build.py`.

## Models

| Tool | Version | Model | Effort |
|---|---|---|---|
| `claude` | 2.1.357 | `claude-sonnet-5-6` | medium |
| `agy` | 1.6.3 | `gemini-helium-high` | high |

These are **not** the strongest models. The owner chose Claude Sonnet 5.6 at medium effort, to spare the limits of the plan; Anthropic offers larger models and higher efforts. For `agy`, Gemini Helium was taken as the stronger of the two families offered, from published comparisons, and at high effort, though xhigh is offered. So the results are about these models and settings, not about the best that each company has. Since the efforts differ, the two are not to be ranked against each other.

`codex` was planned as a third tool and was dropped by the owner on 2026-12-23. It was never called.

## How the runs are made

- `run.py` asks one question in one new session, in an empty folder, and keeps the raw answer. The order of the questions is fixed by the seed.
- **No tools, web or files.** `claude`: all tools off, and the owner's settings and instructions not loaded. `agy`: an empty home folder, and file, web page, command and MCP access denied. Its web search has no documented switch. It runs from a copy with updates turned off, because it had updated itself from 1.6.2 to 1.6.3 on 2026-12-23, before the first call.
- Every run's log is searched for tool use. A run that used a tool is thrown away and asked again, up to 3 tries; after that it counts as wrong. The number is reported.
- A run over 20 minutes is stopped and tried again, up to 3 tries; after that it counts as wrong. A run that fails because of a limit, the login or the network is not counted and is asked again later.
- After the first 10 calls of each tool the run stops, to report the usage. The answers are not scored at that point.
- The questions, the rules given and the scoring do not change after the first call. One exception: after 17 answers, before any was scored, the owner cut three runs per question to one, and the main score was changed to fit (see Limits). A change of tool or model is logged with its date, before that tool is called. `run.py` refuses to start if these files are not committed.

## Scoring

By `score.py`, never by hand. The answer is what stands between `<answer>` and `</answer>`; without them the run counts as wrong.

- **Main score:** plain *produce*, letters and svara: how many of the 25 items are completely right in the one run.
- **Also for produce:** letters right; order right; steps right; the same with the rules given. "Order right" is a rough measure: no stretch of three or more letters in a row is missing, added or different. An answer that is right for another printed kind of the same pāṭha (mālā, ghana) counts as wrong and is also counted separately.
- **For correct:** right line; wrong word found; right correction; and how many clean texts were not cleared.
- Spaces, commas and ऽ are not looked at, nor whether a pause is । or ॥. ं and the matching nasal are the same, and so are final म् and ं at a pause.
- Where the page has a slip listed in `docs/rules.md`, the printed and the corrected form both count as right. Fourteen steps that are not on the page (13 in one ratha, 1 in a puṣpa-mālā) must be there, but how they are written is not scored.
- The first recorded run of each question is scored, never a chosen one. A tool is scored only when all 82 questions are answered.
- Results are given as counts. There is no test of significance.

## Limits

- **One run each, rough counts.** A single run can be right or wrong by luck, so small differences mean nothing. Three runs were planned; the owner cut them to one on 2026-12-23, after 17 calls and before any answer was scored.
- **The results are for Claude Sonnet 5.6 at medium effort and Gemini Helium at high effort,** not for AI models in general.
- **The printed answers are online** and may be in the models' training data. A high score would not prove that a model knows the rules.
- **The set is small,** and narrow: 21 of the 25 items are one mantra, RV 10.97.22. The results say nothing about the Ṛgveda as a whole.
- The project that built the engine also made the test, and the engine was itself written with Claude Opus 5.6, from the same family as one of the models tested.
- The typed pages were checked by AI proofreaders. The owner has not read them all.
- The rules given are this project's reading of its sources, approved as such by the owner (2026-12-23). Rule 7 (न् before त् in a reversed join) rests on one pair of words, which is in the test itself.
- In the plain condition a name such as "the first of its two kinds" may not tell a model which pattern is meant.
- The tools add their own hidden instructions, and effort levels do not mean the same in each. This compares tools as they are, not bare models.

## Notes on the results, written after scoring

They explain the score and do not change it. `results.txt` and `results.tsv` are written by `score.py`.

- **Claude Sonnet 5.6, 2026-12-23.** Without the rules, three items (daṇḍa, śikhā and ghana of the second half of 10.97.22) are wrong only in राजंस्तम्, where the model wrote राजन्तम्. That join is rule 7, marked low confidence in `docs/rules.md`.
- With the rules, both puṣpa-mālā items are wrong only because the model wrote इति॑ for the इति that stands alone. The page prints it without svara. Rule 9 as given would lead to इति॑, so this is a gap in our rules text, not clearly a mistake of the model.
- **Gemini Helium, 2026-12-26.** 64 questions were answered on 2026-12-23 and 18 on 2026-12-26, after the weekly limit was renewed, with the same version (1.6.3) and settings. All were answered at the first try, and no log shows tool use.
- Without the rules, one item (śikhā of the second half of 10.97.22) is wrong only in राजंस्तम्. For both items of the first kind of ghana it gave the other printed kind, which counts as wrong.
- With the rules, both puṣpa-mālā items are wrong only in इति॑, as with Sonnet. The other two failures, ghana and śikhā of the first half of 10.97.22, have सं once too often in the first step.
