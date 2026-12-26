# Preregistration

Written on 2026-12-22, before any engine code. The git tag `preregistration` marks this version. Later changes are allowed only as dated entries in the log at the end, and the README must report the results against the targets below, met or not.

## What is being tested

An engine takes the padapāṭha of a Ṛgveda mantra (Śākala śākhā) and produces the 11 pāṭhas by the rules in `docs/rules.md`. No machine learning is used. The 11 structures, their sources and confidence are in part 1 of that file.

**The text.** Saṃhitā and padapāṭha come from वेद.com: 10,552 mantras and about 163,000 padapāṭha words. By decision of the project owner this text is the authority. A suspected typing error is listed and shown to the owner; it is never corrected silently.

## Test 1. Order

The order layer handles only numbers. It must match exactly:

- all pāṭhas and named options as printed for RV 10.97.22 in Sātavaḷekar 1940, pp. 792-805, with the differences listed in part 3 of `docs/rules.md`;
- these properties for every n from 1 to 40: every word appears, the start and end are right, reversed runs are true reversals, and ratha returns "not established" for unequal wheels.

**Target:** 100%. Anything less is a bug.

## Test 2. Rebuild exam

Join each half-verse's padapāṭha in natural order and compare it with the saṃhitā.

**Split, by maṇḍala:**

| Part | Maṇḍalas | Mantras |
|---|---|---|
| Development | 1, 2, 3, 5, 6, 7, 9, 10 | 8,247 |
| Hold-out | 4, 8 | 2,305 (21.8%) |

Maṇḍala 4 is a family book and 8 is a mixed one. The printed test mantras are in maṇḍalas 1, 3 and 10, so none is in the hold-out.

**What has already been seen of the hold-out.** Word counts, half-verse counts and character counts were made over the whole text. Two spelling habits were also counted over the whole text (visarga or स् before a sibilant, and anusvāra or nasal before a stop). The Prātiśākhya describes the whole Ṛgveda, so its word lists already contain irregular words of maṇḍalas 4 and 8. The hold-out therefore tests how well the rules were turned into code. It does not test the discovery of unknown exceptions. No joining engine has been run on any part.

**Rules for the hold-out:**

- It is opened once, after the development score is final and the code is tagged `holdout-ready`.
- Normalising code may run on it earlier, but only to report characters it does not know.
- After it is opened, its first score is the reported score. Later fixes are reported separately.

**Compared after normalising.** Only these differences are ignored:

1. spaces, daṇḍas, verse numbers and references;
2. `:` typed for visarga, and other encoding slips, each on a published list that is frozen with the `holdout-ready` tag;
3. anusvāra or the matching nasal for a word-final म् before a stop;
4. ऽ written or not where अ is absorbed.

The digits १ and ३ that carry svara marks for kampa are part of the text and are **not** removed as verse numbers. Any further difference to be ignored must be added to the log with the score before and after.

**Scores.** Each is given for letters only, and for letters with svara:

- half-verses that match completely;
- joins between two words that match.

How they are counted:

- **Everything stays in the score.** Suspected data errors, irregular words and half-verses the engine cannot handle count as mismatches.
- **A join** is the place where word i meets word i+1. It matches when the last syllable of word i and the first syllable of word i+1, after joining, equal the saṃhitā. The two texts are aligned by a script that is frozen with the `holdout-ready` tag. If a join cannot be aligned, it counts as a mismatch.
- **Two baselines** are reported next to the engine: the words written one after another with no change, and the score only on joins where the saṃhitā differs from the separate words. Many joins need no change, so the plain join score alone looks better than it is.

**Targets on the hold-out:**

| Score | Letters | Letters with svara |
|---|---|---|
| Joins | 99% | 98% |
| Half-verses | 95% | 90% |

These are goals, not predictions.

**No memorising.**

- An exception needs a cited source, normally a Prātiśākhya sūtra. A word is never added because the exam failed.
- An **exception** is any rule or list entry that names particular words, hymns or seers, including the word lists of the Prātiśākhya. The report gives the number used, and the score without them.
- Every mismatch in the development part is sorted into: our bug, irregular word without a source, or suspected data error. In the hold-out, a random sample of 100 mismatches (seed 108) is sorted, or all of them if there are fewer.

**What this exam cannot show.** It tests joins in natural order only. It says nothing about reversed joins or इति repetitions.

## Test 3. Printed pāṭhas

This is the only test here of reversed joins. It is a **consistency check, not an independent test**: these pages were read before the rules were written, and several rules on pauses, reversed joins and इति cite them. The pages are typed by hand into the test files, and the project owner checks the typing against the page images before they count.

| Text | Pāṭhas | Pages |
|---|---|---|
| RV 10.97.22 | all 11, with all kinds | 792, 794-801, 804-805 |
| RV 1.1.1 with 1.20.1 | ratha of two mantras | 802-803 |
| RV 1.22.19 | ratha, three wheels | 804 |
| RV 1.10.1 | ghana | 806 |

Pages 793, 807 and 808 print forms outside the 11 (pañcasandhi and ghana-vallabha). Their two-word joins may be used as extra join tests and are reported separately.

**Target:** every printed unit matches in letters and svara. Two scores are given, always together:

1. **Raw:** against the page exactly as printed.
2. **Corrected:** after setting aside slips of the print.

A mismatch may be called a slip only if another printed page shows the engine's form for the same words, or if the project owner rules on it from the page image. A rule that the engine itself uses is not evidence. Every slip is published with its evidence. The ones listed in part 3 of `docs/rules.md` need the same evidence.

For print only, two more spelling differences are ignored: anusvāra or the matching nasal inside a word, and ं or ँ before स् where न् was changed.

**Limit.** This is one book and five passages. Passing it does not prove the reversed joins of the whole Ṛgveda. An independent test needs reversed joins that were not read while the rules were written: another printed Ṛgveda jaṭā or ghana text, or a reciter's marking of a sample sheet (planned for P3). If neither is found, the README says so.

## Trust levels of the corpus

| Level | Meaning |
|---|---|
| `printed` | matches a printed source |
| `reviewed` | marked correct by a reciter |
| `rebuild-pass` | every join is in natural order and matches the saṃhitā |
| `generated` | made by the rules only |

A row takes the level of its weakest join. A `generated` row is never published without that label. Rows whose structure is an extension or an open question say so. Output is described as "generated by the cited rules", never as certified or authentic.

## Test 4. AI models

**Question.** How well do current AI models produce and correct the pāṭhas?

**Items.** Only items whose answer is confirmed by the printed pages in test 3. There are 25:

| Text | Items |
|---|---|
| RV 10.97.22, each half | krama, jaṭā, krama-mālā, puṣpa-mālā, śikhā, rekhā, daṇḍa, ghana first kind, ghana second kind: 9 × 2 = 18 |
| RV 10.97.22, whole | dhvaja, ratha dvicakra, ratha catuścakra: 3 |
| RV 1.10.1, each half | ghana second kind: 2 |
| RV 1.22.19 | ratha tricakra: 1 |
| RV 1.1.1 with 1.20.1 | ratha of two mantras: 1 |

Where the page has a listed slip, both the printed and the corrected form are accepted. The test is small, so results are given as counts. No claim is made about all mantras.

**Tasks:**

1. **Produce.** Given the padapāṭha of a half-verse, the saṃhitā, and the name of the pāṭha, write the pāṭha with svara.
2. **Produce with the order.** The same, with the word-number order also given. This separates knowing the pattern from making the joins.
3. **Correct.** Given a printed pāṭha with one planted error, name the wrong word and correct it. There are 16 items, drawn from the 25 by a script (seed 108): 12 with one error, 4 each of order, letters and svara, and 4 with none.

**Models.** The strongest model available on the test day through each of the command-line tools `claude`, `codex` and `agy`. Names, versions and dates are recorded.

**Conditions.** A new session for each item, an empty folder, no project files, and no tools or web access. If a tool cannot switch web access off, that is reported. Each item is run 3 times, and all runs are reported. The exact prompts are committed before the first run.

**Main score.** Task 1, letters with svara: the number of the 25 items that are completely right in at least 2 of the 3 runs. Everything else is secondary.

**Scoring.** By script, unit by unit, after the same normalising as in test 2: order correct, letters correct, letters with svara correct. For task 3: right word found, right correction, and false alarms on clean items.

**Known weakness.** The printed book is on the internet, so a model may have seen it. High scores would not prove understanding. The engine is built by the same project that runs the test, so the prompts, raw answers and scoring script are published for others to check.

## Things we will not do

- Change a target after seeing a hold-out result.
- Leave out a failed test from the README.
- Use a rule from another Veda without saying so.
- Call this the first engine of its kind without a proper search.

## AI assistance

These documents were written with an AI assistant (Claude). It read the page images and the scanned texts named in `docs/rules.md`, and the project owner approved the 11 structures.

## Change log

| Date | Change | Reason |
|---|---|---|
| 2026-12-22 | First version | |
| 2026-12-22 | Half-verse ends in the padapāṭha are found by comparing it with the daṇḍas of the saṃhitā | The padapāṭha does not mark them. Only the place of the pause is taken from the saṃhitā, never a spelling or a svara |
| 2026-12-22 | Three more print slips added to `docs/rules.md`, part 3 (pp. 796, 804, 806) | Found while typing the pages, before any join rule was written |
| 2026-12-22 | SAT p. 802 is not typed yet. It is to be typed in P3, for its joins only | It speaks two mantras wheel by wheel; the engine speaks step by step (`docs/rules.md`, part 1) |
| 2026-12-22 | Hold-out opened for characters only, as allowed: one unknown private-use character, U+F131, in the saṃhitā and one comma in the padapāṭha (both reported, left in place) | No other output on the hold-out was looked at |
| 2026-12-22 | Encoding slip added: ॠ typed for र्ऋ, 54 texts in the development part, for example RV 1.117.5 | The loader repairs and reports it |
| 2026-12-22 | First development scores, with the general rules and the visarga lists only: joins 96.52% letters, 95.66% with svara; half-verses 75.64% and 71.84%. Baseline of unchanged words 49.69% and 49.10%. Joins that need a change 93.41% and 91.76% | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | The general join rules were coded from the scanned text before their wording was checked on the page images, against the rule in `docs/rules.md` | To be made good before the tag `holdout-ready` |
| 2026-12-22 | Word lists of RPr paṭalas 2, 4, 5 and 7-9 and the metrical rule 8.36-40 entered. Development scores: joins 98.63% letters, 97.79% with svara; half-verses 88.93% and 84.40%; joins that need a change 97.82% and 96.21% | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Correction to the row above: 93 list entries had been entered without being read one by one. All were then read; six misread words were corrected and one entry left out. Development scores now: joins 98.64% letters, 97.80% with svara; half-verses 88.96% and 84.41%; joins that need a change 97.84% and 96.23%. In 746 half-verses the letters match and only the svara differs; a computed comparison suggests that most of these are places where the two source texts disagree with each other | Record. Source text and targets unchanged, hold-out not opened |
| 2026-12-22 | 302 svara corrections in the padapāṭha of the development part, approved by the owner as one group. They were found through the exam's own mismatches, so they raise its svara scores by construction: joins 97.80% to 98.08%, half-verses 84.41% to 86.25%; letters unchanged. The exam reports the score as typed (`--as-typed`) beside the corrected one, and the score as typed is the one measured against the targets. The hold-out has had no such corrections | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Second round on the letters, guided by the development mismatches: more sūtras of paṭalas 2, 4, 5, 7 and 8 coded, and mistakes in the first word lists corrected (`docs/rules.md`, status of the code). Development scores as typed: joins 98.98% letters, 98.14% with svara; half-verses 91.84% and 87.19%; joins that need a change 98.35% and 96.75%. With the 302 svara corrections: joins 98.43%, half-verses 89.03% with svara. Without any list entry, as typed: joins 96.87% and 96.02%, half-verses 79.21% and 75.25% | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Pādas now found by RPr 17.22-39 instead of the nearest metre; about 60 list entries put right and conditions of paṭala 9 restored (`docs/rules.md`, status of the code). Development scores as typed: joins 99.14% letters, 98.33% with svara; half-verses 93.17% and 88.50%; joins that need a change 98.57% and 97.02%. With the 302 svara corrections: joins 98.61%, half-verses 90.33% with svara. Without any list entry, as typed: joins 96.93% and 96.10%, half-verses 79.60% and 75.65% | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 105 letter corrections in the padapāṭha of the development part, approved by the owner from a list of 107 (two were wrong suggestions and are left out). They were found through the exam's own mismatches, so they raise its scores by construction. Development scores with all corrections: joins 99.21% letters, 98.68% with svara; half-verses 93.79% and 90.92%. The as-typed scores in the row above are unchanged and remain the ones measured against the targets | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Two more corrections approved by the owner: padapāṭha of 10.65.1 (अर्यमा) and saṃhitā of 10.74.1 (वनुं वा), making 107. With all corrections: joins 99.21% letters, 98.68% with svara; half-verses 93.81% and 90.94%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | The coded sūtras were compared with the page images, which makes good the row above on rules coded from scanned text, except 5.5-11, whose pages are missing from the Sanskrit scan (`docs/rules.md`, status of the code). The lists now have 997 and 687 entries. Development scores as typed: joins 99.30% letters, 98.50% with svara; half-verses 94.18% and 89.48%; joins that need a change 98.86% and 97.32%. With all corrections: joins 99.38% and 98.86%, half-verses 94.82% and 91.92%. Without any list entry, as typed: joins 96.95% and 96.12%, half-verses 79.71% and 75.76%. The half-verse targets (95% and 90%) are not reached as typed | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Faults of the exam itself, found by a review before the hold-out: (1) the comparison ignored the nasal sign everywhere, but this document allows that only for a word-final म्; it is now as written here. (2) A character unknown to the comparison was dropped; it now counts as a mismatch. (3) A half-verse the engine cannot handle stopped the run; now it and all its joins count as mismatches. The comma in the hold-out padapāṭha stays and falls under this. (4) The score without exceptions left some words of the code in; four word sets are now emptied too. (5) `--holdout` now needs the tagged commit, a clean tree and no earlier opening | Scores fall. Before: half-verses as typed 94.18% letters, 89.48% with svara. After: see the next row |
| 2026-12-22 | RPr 5.29, 5.48 and 5.50 coded, 2.35 narrowed, and six words added to those fused with उ. Development scores as typed: joins 99.27% letters, 98.47% with svara; half-verses 93.72% and 89.04%; joins that need a change 98.80% and 97.26%. With all corrections: joins 99.34% and 98.82%, half-verses 94.35% and 91.46%. Without exceptions, as typed: joins 96.72% and 95.89%, half-verses 78.08% and 74.18%. The half-verse targets are not reached | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | The remaining development mismatches were sorted, and faults of our own that this showed were fixed (`docs/rules.md`, fifth round and what remains). Development scores as typed: joins 99.34% letters, 98.54% with svara; half-verses 94.45% and 89.75%; joins that need a change 98.90% and 97.36%. With all corrections: joins 99.41% and 98.90%, half-verses 95.09% and 92.18%. Without exceptions, as typed: joins 96.72% and 95.89%, half-verses 78.25% and 74.35%. As typed, the half-verse targets are still not reached. The mismatches with svara only (478 half-verses) are counted but not yet sorted one by one | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | The hold-out report will also give the score without the 25 words in ओ that the project itself sorted by meaning, beside the score without all exceptions. It will say that the hold-out score is the one to quote and that the development scores are optimistic, because the later rounds of rules were guided by development mismatches | Addition, before the hold-out is opened. Targets unchanged |
| 2026-12-22 | 30 more letter corrections in the padapāṭha of the development part, approved by the owner one by one from a list (B1-B30), making 137. They were found through the exam's own mismatches, so they raise its scores by construction. With all corrections: joins 99.43% letters, 98.92% with svara; half-verses 95.27% and 92.35%. The as-typed scores are unchanged and remain the ones measured against the targets | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 30 more letter corrections in the padapāṭha of the development part, approved by the owner from the same list (B31-B60), making 167. They raise the scores by construction. With all corrections: joins 99.45% letters, 98.94% with svara; half-verses 95.46% and 92.52%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 30 more letter corrections in the padapāṭha of the development part, approved by the owner from the same list (B61-B90), making 197. They raise the scores by construction. With all corrections: joins 99.47% letters, 98.96% with svara; half-verses 95.64% and 92.69%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 31 more letter corrections in the padapāṭha of the development part, approved by the owner from the same list (B91-B120, and B196, which sandhi hides), making 228. They raise the scores by construction. With all corrections: joins 99.49% letters, 98.99% with svara; half-verses 95.82% and 92.86%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 30 more letter corrections in the padapāṭha of the development part, approved by the owner from the same list (B121-B150), making 258. They raise the scores by construction. With all corrections: joins 99.51% letters, 99.01% with svara; half-verses 96.00% and 93.04%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 43 more letter corrections in the padapāṭha of the development part, approved by the owner from the same list (B151-B195 without B155 and B161), and one taken back (B116, RV 9.74.7), making 300. They raise the scores by construction. With all corrections: joins 99.55% letters, 99.05% with svara; half-verses 96.29% and 93.31%. Two misread entries of our lists (2.68, 2.69) and the condition of 1.102 were corrected from the page (`docs/rules.md`, sixth round), which raised the as-typed scores: joins 99.35% letters, 98.55% with svara; half-verses 94.48% and 89.78% | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | Seven more faults of our own fixed, found while checking the remaining suspected typing errors (`docs/rules.md`, sixth round). Development scores as typed: joins 99.35% letters, 98.56% with svara; half-verses 94.53% and 89.83%. With all corrections: joins 99.56% and 99.06%, half-verses 96.34% and 93.36%. Without exceptions, as typed: joins 96.72% and 95.90%, half-verses 78.28% and 74.37%. As typed, the half-verse targets are still not reached | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 62 letter corrections in the saṃhitā of the development part, approved by the owner from a list (A1-A66 without A7, A12, A25 and A64), making 362. The padapāṭha gives the corrected letters by the rules, so they raise the scores by construction. With all corrections: joins 99.61% letters, 99.11% with svara; half-verses 96.71% and 93.71%. As-typed scores unchanged | Record. Targets unchanged, hold-out not opened |
| 2026-12-22 | 141 more letter corrections, approved by the owner from a list (C1-C138 without C136): 140 in the padapāṭha, 1 in the saṃhitā (7.20.5), making 503. They add 22 words, so the joins with corrections are now 115,596. They raise the scores by construction | Record. Scores in the next row |
| 2026-12-22 | The pāda division now also weighs the metre that prevails in the hymn (RPr 17.25; `docs/rules.md`, seventh round). Its weight was chosen on the development part. Development scores as typed: joins 99.37% letters, 98.58% with svara; half-verses 94.65% and 89.93%; joins that need a change 98.96% and 97.43%. With all corrections: joins 99.71% and 99.22%, half-verses 97.65% and 94.60%. Without exceptions, as typed: joins 96.74% and 95.92%, half-verses 78.36% and 74.43%. As typed, the half-verse targets are still not reached | Record. Targets unchanged, hold-out not opened |
| 2026-12-23 | Three more letter corrections approved by the owner (D1-D3: 1.116.5, 10.82.1, 5.87.3), making 506. With all corrections: joins 99.71% letters, 99.22% with svara; half-verses 97.66% and 94.61%. As-typed scores unchanged. The hold-out report will also say that the weight of the hymn's metre (RPr 17.25) was chosen by testing on the development part | Record. Targets unchanged, hold-out not opened |
| 2026-12-23 | Changes after a fresh review, before the hold-out. The exam: a wrong path or unreadable text no longer uses up the one opening; mismatches are saved before anything is printed; the report also gives the number of exceptions, the joins of RPr 4.36 apart, and the Python version. The engine: a half-verse it cannot handle no longer spoils the other half-verses of its mantra, and equal pāda divisions are treated alike on every Python version. Development scores unchanged, except without exceptions, as typed: half-verses 78.35% and 74.43% | Record. Targets unchanged, hold-out not opened |
| 2026-12-23 | **Rules frozen**, by the owner's decision. No change to the rules, the word lists, the weights or the corrections until the hold-out has been opened | The tag `holdout-ready` follows only when the owner says so |
| 2026-12-23 | **Hold-out opened once**, at the tag `holdout-ready` (fa20eb3): `docs/holdout.txt` and `docs/holdout_mismatches.tsv`, committed unedited. Joins 98.64% letters, 97.62% with svara; half-verses 92.93% and 87.97%. Without exceptions: joins 95.51% and 94.50%, half-verses 78.33% and 74.40%. Without the list of words in ओ: the same as with it. **All four targets are missed** | This is the reported score. It is never rerun or replaced. Any rule change from here on is labelled post-hold-out |
| 2026-12-23 | How the sample of 100 hold-out mismatches is drawn and used, written **before it is drawn**. The unit is one row of `docs/holdout_mismatches.tsv` (743 rows in 553 half-verses; the owner and the project have seen only the totals and the one half-verse that could not be read). Draw: `random.Random(108).sample(range(743), 100)` over the rows in file order. Each row gets one class: *our fault* (a cited rule that we lack, misread or apply wrongly, a wrong pāda division, or our loader); *irregular word* (no rule found; the text is not doubted); *other spelling* (the source writes the same sound another way); *suspected typing slip* (the saṃhitā and padapāṭha of the project's text cannot both be right by the rules, and a second text or the same word elsewhere supports another reading); *undecided*. A doubtful row is never called a slip. Estimate with slips removed: a join counts as mended if its row is a slip; a half-verse counts as mended only if every row of it is a slip, and is weighted by 1 / its number of rows; totals are scaled by 743 / 100, with a 95% bootstrap interval (10,000 draws, seed 108) | The preregistration fixed 100 and seed 108 but not the unit or the estimate. The hold-out score is not touched, and the estimate is not a score |
| 2026-12-23 | Sample of 100 hold-out mismatches sorted, as fixed before the draw: `docs/holdout_sample.tsv`. 63 suspected typing slips, 22 our fault, 11 other spelling, 2 irregular words, 2 undecided. Each slip was tried in memory: with the other reading its join matches. **Estimate, not a score,** with such slips removed: joins 99.3% letters (95% interval 99.1 to 99.6) and 99.3% with svara (99.0 to 99.6); half-verses 96.3% (95.1 to 97.5) and 95.4% (94.1 to 96.8). The sorting was done by an AI model with VedaWeb's texts as a second witness, which is not independent; the owner has ruled on none of these slips, and none is in `corrections.tsv` | The reported score stays 98.64 / 97.62 and 92.93 / 87.97, all four targets missed |
| 2026-12-23 | **Phase 2 closed.** Known faults of ours from the sample, not yet mended: ऊम् इति for ऊँ इति (32 places in maṇḍala 4) is not read; RPr 4.84 before चन्द्र is missing outside compounds; ससाह of RPr 9.50 is misspelt in our list; pādas are sometimes divided wrongly | Any fix is labelled post-hold-out |
| 2026-12-23 | **Post-hold-out rule changes**, approved by the owner: ऊम् इति is read as ऊँ इति; RPr 4.84 also covers पुरु, पृथु and अधि as separate words; ससाह of RPr 9.50 is spelt rightly in our list. New command `--post-holdout`, which writes `docs/post_holdout.txt` and cannot write `docs/holdout.txt`. Post-hold-out, as typed, maṇḍalas 4 and 8: joins 98.93% letters and 97.91% with svara, half-verses 93.67% and 88.58%. Development, as typed: 99.38% and 98.58%, 94.67% and 89.94% | **The hold-out score stays 98.64 / 97.62 and 92.93 / 87.97.** The new figures are not a test on unseen text, because these mismatches had been read |
| 2026-12-23 | **Test 3 (print), first run, provisional:** the typed pages are still being checked against the images. Two things differ from the plan above. (1) One more spelling difference is ignored: ं or म् for a final म् at a pause, which the print writes both ways. (2) Text supplied in brackets is not compared | Steps matching raw: 355 of 445 before (1), 437 after. Corrected: 443 of 445; the other two (pp. 804, 806) need the owner's ruling. Whole units raw: 85 of 143 before, 135 after. The reversed-join rules were written with these pages in view, so this shows consistency, not independent proof |
| 2026-12-23 | The typed pages of test 3 were checked against the page images by three separate AI proofreaders, who read each page before seeing the typed text: no differences, and the slips listed in `docs/rules.md` are on the pages. Krama units of three or more words (RPr 10.3-10.11) are coded for krama and jaṭā | Test 3 is unchanged and no longer provisional: raw 437 of 445 steps, corrected 443 |
| 2026-12-23 | Kampa in reversed joins (`RV-SK-REV-06`) decided by the owner between two readings, after test 3 was run. No printed step has such a case | Test 3 unchanged: raw 437 of 445, corrected 443 |
| 2026-12-23 | Corpus rows also carry notes: `rule-choice` (sources disagree and the owner chose), `open:` with a rule id (question not settled), `extension`, `samhita-differs` (a join in natural order does not match the saṃhitā), `source-corrected`, and `source-text` for the padapāṭha, which is copied and not made. A row counts as `printed` only if every step matches the page as printed. The इति repetition is not in the saṃhitā, so no row that has one can be `rebuild-pass` | None: labels only |
| 2026-12-23 | **Deviation in test 3.** The plan says the project owner checks the typed pages before they count. The owner instead gave the check to another AI session, which used three AI proofreaders and found no differences. The owner has not read the typed pages himself | The score stands on an AI check of an AI's typing, and is to be quoted with that remark |
| 2026-12-23 | Review of phase 3 by a fresh AI reviewer. Mended: a change that a neighbour causes was also made away from that neighbour (RPr 10.5); वः wrongly got र् in some reversed joins; न् before इति now keeps its form (RPr 10.20). Labels: new level `source` for the padapāṭha rows, which are copied and not made (they were `rebuild-pass`); `samhita-differs` now also covers differences inside a word and at the end of a half-verse; `open:RV-SK-KRM-06` marks half-verses with three words in a row that were said before, as a hint of a samaya; two-word half-verses are always `extension` | Test 3 unchanged: raw 437 of 445, corrected 443 |
| 2026-12-23 | The owner ruled that the two undecided steps of test 3 (कर्माणि॒ on p. 804, येमि॒रे॒ on p. 806) are slips of the print. The page as printed counts as before | Test 3: raw 437 of 445 as before, corrected 445 of 445 |
| 2026-12-23 | Three post-hold-out corrections to the padapāṭha of maṇḍala 8, approved by the owner: 8.44.22 (two) and 8.49.9. They are in the separate list, marked post-hold-out; the source file is unchanged | The hold-out score is not touched. The post-hold-out score as typed leaves such corrections out, so it does not change either |
| 2026-12-23 | Test 4, before any model was called: (1) task 2 now gives the joining rules as well as the order, and task 3 is asked in both conditions too, so there are 82 questions; (2) prompts, scoring, model names, tool versions and the number of runs (3) are fixed in `ai_test/`; (3) "order correct" is measured as described in `ai_test/README.md`. Items, seed, main score and number of runs are as registered | The owner asked for two conditions, plain and with rules, on 2026-12-23. The cost is that knowing the order and knowing the joins are no longer separated by the prompts, only by the scores |
| 2026-12-23 | Test 4, before any model was called: the Claude model is `claude-opus-5-6`, not `claude-fable-5-2`. The registered "strongest model available" is therefore not met for `claude`, nor for `codex`, whose account is not offered OpenAI's strongest | Chosen by the owner, to spare the limits of the plan. `ai_test/README.md` says so beside the table |
| 2026-12-23 | `ai_test/rules.txt` approved by the owner as this project's reading of its sources | Record. The text is unchanged |
| 2026-12-23 | Test 4, before any model was called: `agy` is 1.6.3, not 1.6.2, and is kept at that version | It had updated itself, and `run.py` refused to start |
| 2026-12-23 | Test 4, after the first calls to `agy` had begun, before any call to `claude`, and before any answer was read or scored: `codex` is dropped, never having been called, and the Claude model is `claude-sonnet-5-6` at medium effort, not `claude-opus-5-6` at high. Two tools and 492 runs remain | Chosen by the owner, to spare the limits of the plan. Questions, scoring and number of runs are unchanged |
| 2026-12-23 | Test 4, after 10 answers from `claude` and 7 from `agy`, before any was scored: one run for each question, not three. The main score is now the number of the 25 items that are completely right in the one run. The first recorded run is scored, never a chosen one, and a tool is scored only when all 82 questions are answered | Chosen by the owner after seeing the usage of the first calls, not the scores. The results are rough counts. `agy` stops at its weekly limit and is finished after 27 December |
| 2026-12-23 | Post-hold-out changes to the exam's comparison (`_split` in `exam.py`), made in phase 4 for the checker and entered here late, after the self-audit: it also gives the place of each unit in the text, and a sign with no letter before it no longer stops it | The post-hold-out score was run again with the present code: `docs/post_holdout.txt` came out the same, byte for byte. The hold-out score is not run again |
| 2026-12-23 | Test 4: `claude` (Sonnet 5.6, medium) scored, 82 of 82 questions, one run each. Main score, question alone: 7 of 25; with the rules: 22 of 25. Mistakes corrected 12 of 12 and clean texts cleared 4 of 4, both ways. Entered here late | `ai_test/results.txt`. `agy` is not scored before 82 of 82 |
| 2026-12-23 | The lone इति in puṣpa-mālā is written without svara, as printed (`RV-SK-ITI-10`), ruled by the owner. Whether it is recited is open. One item (34) added to the reciter's sheet, before any reciter had it | No text of the engine changed. Test 4 unchanged |
| 2026-12-26 | Test 4: `agy` (Gemini Helium, high, 1.6.3) scored, 82 of 82 questions, one run each: 64 answered on 2026-12-23, 18 on 2026-12-26. Main score, question alone: 7 of 25; with the rules: 21 of 25. Mistakes corrected 12 of 12 and clean texts cleared 4 of 4, both ways. **Test 4 is finished** | `ai_test/results.txt`. Questions, rules and scoring unchanged |
| 2026-12-26 | The owner accepts the engine's text **provisionally**, so that work can go on while reciters are being asked. No reciter has marked the sheet yet | No trust level changes: `reviewed` still means marked correct by a reciter, and the notice "Not checked by a reciter" stays. Whatever a reciter corrects will be mended and entered here |
| 2026-12-26 | Decided by the owner: (1) the answer key of the reciter's sheet is taken out of the repository and kept locally, so that the marking is not influenced; it stays in the git history, and can be put back once a reciter has marked the sheet. (2) Vedic text and pāṭhas quoted in the repository stay under CC BY 4.0, with credit to वेद.com. The 1940 edition of Sātavaḷekar is now credited by name | No score or text changes |
| 2026-12-26 | Decided by the owner: the examples typed from Sātavaḷekar's edition of 1940 stay in the repository, with credit to the editor and the publisher. The owner accepts the small risk that something in the edition is still protected | No score or text changes. The repository stays private until a reciter has marked the sheet |
| 2026-12-26 | Decided by the owner: the repository is made public now, before a reciter has marked the sheet. This replaces the earlier decision to wait | No score, text or label changes: "no reciter has checked the text" stays until one has. The corpus is not published with it |
| 2026-12-26 | Decided by the owner: the corpus is published now, as the release `corpus-1` (engine 04c57b9), before a reciter has marked the sheet | Every row keeps its trust level. The release says that no reciter has checked it. If a reciter corrects a rule, a new release replaces it, and the old one is marked as superseded |
