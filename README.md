# Śikṣā

Śikṣā is the Vedāṅga of Vedic sound and recitation. This project is an engine for its rules: how Vedic words join, how their svara changes, and in what order they are recited. (In Hindi, *shiksha* also means education; this is not an education app.)

**Status: in development.** Version 1 covers one Veda and one śākhā: the Ṛgveda, Śākala śākhā. **No reciter has checked its text yet.**

The work is described in a [paper](paper/shiksha.pdf) (preprint, not peer reviewed), and the whole text can be read in an [interactive map](https://gahlautabhinav.github.io/shiksha/).

## Main result

The engine joins the separate words of the padapāṭha and is compared with the saṃhitā, letter by letter and svara by svara. The rules were written on eight maṇḍalas. The other two (4 and 8) were the hold-out, opened once. (Before the engine existed, characters, words and two spelling habits had been counted over the whole text, these two included.) The targets were fixed before the engine was written.

| Hold-out score | Joins: letters | Joins: with svara | Half-verses: letters | Half-verses: with svara |
|---|---|---|---|---|
| **Engine** | **98.64%** | **97.62%** | **92.93%** | **87.97%** |
| Target | 99% | 98% | 95% | 90% |
| Result | missed | missed | missed | missed |

**All four targets were missed.** For comparison, writing the words side by side with no change gets 48.20% of the joins right in letters. On the joins that need a change, the engine gets 97.58% right in letters and 95.66% with svara. Without the exceptions (rules and lists for particular words, mostly from the Prātiśākhya), the four scores are 95.51%, 94.50%, 78.33% and 74.40%.

This says nothing about reversed joins. Some of those word pairs occur elsewhere in the saṃhitā, but often with other sandhi, so it is no test of them.

**Other figures. None of them is the result:**

| Figure | What it is | Joins: letters | Joins: with svara | Half-verses: letters | Half-verses: with svara |
|---|---|---|---|---|---|
| Development, text as typed | Not computed again on GitHub, which lacks the text. Optimistic: the rules were improved on this part. Measured with the present rules, so later changes are included | 99.38% | 98.58% | 94.67% | 89.94% |
| Development, with approved corrections | Not computed again on GitHub either. More optimistic: the corrections were found through the exam's own mismatches | 99.71% | 99.22% | 97.68% | 94.62% |
| Post-hold-out | Not a test on unseen text: rules were changed after reading the hold-out's mismatches | 98.93% | 97.91% | 93.67% | 88.58% |
| Estimate without typing slips | An estimate, not a score, from 100 sorted hold-out mismatches, 63 of them suspected slips in the source text. An AI model did the sorting, and the project owner has not ruled on most of them | 99.3% | 99.3% | 96.3% | 95.4% |

What was fixed in advance, and the later changes to the rules, the tests and the plan, are in [docs/preregistration.md](docs/preregistration.md).

## Known gaps

- **No reciter has checked the text.** A [sheet for a reciter](docs/reciter_sheet.html) is ready, but nobody has marked it yet.
- **Reversed joins rest on few printed pages.** 437 of 445 steps match the pages. The project counts the other 8 as slips of the print: 6 are shown by another page, and 2 were ruled on by the project owner. These pages were read before the rules were written, so this is a consistency check, not an independent test. An AI typed the pages, and other AI sessions compared the typing with the page images; the project owner has not read it through.
- **Ratha is missing for 8,767 of 10,552 mantras,** because we found no Ṛgveda source for halves of unequal length.
- **Repeated passages (samaya) are only flagged,** not handled in their special way: 4,052 half-verses.
- **Units of three or more words** are made only in krama and jaṭā. In the other vikṛtis this is not settled (3,001 half-verses in ghana).
- **A word split by another word** (RPr 2.78) is not handled, so pāṭhas of RV 5.2.7, 9.86.42 and 10.64.3 come out wrong.
- **In 1,408 of 21,035 half-verses** the engine's saṃhitā is not exactly that of the source, so a join there may be wrong in every pāṭha.
- Some rules are a choice between sources, or rest on a single example. The places we know of are marked in the output, and the open questions are listed in [docs/rules.md](docs/rules.md).

## What it is for

The Ṛgveda is recited in 11 ways, called pāṭhas:

- three natural ones: saṃhitā, pada, krama
- eight built from them: jaṭā, mālā, śikhā, rekhā, dhvaja, daṇḍa, ratha, ghana

The number pattern of each is simple. The hard part is that a new word order needs new sandhi and new svara, and the saṃhitā gives no systematic check of the reversed joins. The engine works these out by rules, and names the rule behind a join. It uses no machine learning.

## What works today

| Part | State |
|---|---|
| Word orders of all 11 pāṭhas, with the named kinds of mālā, ratha and ghana | Working; tested against printed examples |
| Joining words in their natural order, with sandhi and svara | Working; see the main result |
| Joining words in reversed order, and इति repetitions | Working; checked only against a few printed pages |
| Full text of the 11 pāṭhas | Working, with the gaps above; open questions are marked |
| Corpus: the whole Ṛgveda in the 11 pāṭhas | Built by `tools/build_corpus.py`; counts in [docs/corpus.txt](docs/corpus.txt). [Download it](https://github.com/gahlautabhinav/shiksha/releases/tag/corpus-1), or read it in the [map of the Ṛgveda](https://gahlautabhinav.github.io/shiksha/), where every word is a star and the hymns stand in order round a wheel (`site/`, built by `tools/build_site.py`). Of 21,035 krama rows, 21,033 are `generated`: made by rules only, checked by nobody. The other pāṭhas are alike, except pada, which is copied from the source, and saṃhitā, where 19,627 of 21,035 rows match the source |
| A checker that finds the wrong word in a pasted pāṭha and names the rule | Working: command line, a local page and an MCP server for AI tools. It compares with the engine's own text, so where the engine is wrong, the checker is wrong too |

## Try it

Python 3.10 or newer, nothing else to install. On Windows, set `PYTHONUTF8=1` first, or redirected output can fail.

```
git clone https://github.com/gahlautabhinav/shiksha
cd shiksha
```

Then, in Python:

```python
from shiksha_vedanga.join import render
from shiksha_vedanga.order import order, show
from shiksha_vedanga.recite import recite
from shiksha_vedanga.sandhi import samhita
from shiksha_vedanga.text import pada_words

print(show(order("jata", [4])))  # word order of jaṭā for four words

# Ṛgveda 1.1.1, the whole mantra
halves = [pada_words(half)[0] for half in (
    "अ॒ग्निम् । ई॒ळे॒ । पु॒रःऽहि॑तम् । य॒ज्ञस्य॑ । दे॒वम् । ऋ॒त्विज॑म्",
    "होता॑रम् । र॒त्न॒ऽधात॑मम्",
)]
for words in halves:
    print(render(samhita(words).tokens))
for steps in recite(halves, "jata"):
    print(" ॥ ".join(step.text for step in steps))
```

```
1-2-2-1-1-2
2-3-3-2-2-3
3-4-4-3-3-4
4=4
अ॒ग्निमी॑ळेपु॒रोहि॑तंय॒ज्ञस्य॑दे॒वमृ॒त्विज॑म्
होता॑रंरत्न॒धात॑मम्
अ॒ग्निमी॑ळ ईळे॒ऽग्निम॒ग्निमी॑ळे
ई॒ळे॒ पु॒रोहि॑तं पु॒रोहि॑तमीळ ईळे पु॒रोहि॑तम्
पु॒रोहि॑तं य॒ज्ञस्य॑ य॒ज्ञस्य॑ पु॒रोहि॑तं पु॒रोहि॑तं य॒ज्ञस्य॑
पु॒रोहि॑त॒मिति॑ पु॒रःऽहि॑तम्
य॒ज्ञस्य॑ दे॒वं दे॒वं य॒ज्ञस्य॑ य॒ज्ञस्य॑ दे॒वम्
दे॒वमृ॒त्विज॑मृ॒त्विजं॑ दे॒वं दे॒वमृ॒त्विज॑म्
ऋ॒त्विज॒मित्यृ॒त्विज॑म्
होता॑रं रत्न॒धात॑मं रत्न॒धात॑मं॒ होता॑रं॒ होता॑रं रत्न॒धात॑मम्
र॒त्न॒धात॑म॒मिति॑ रत्न॒ऽधात॑मम्
```

`4=4` is the last word repeated with इति. `render` puts no spaces between words.

### Say or check a pāṭha

From the project folder:

```
python -m shiksha_vedanga say jata --pada "अ॒ग्निम् । ई॒ळे॒ । पु॒रःऽहि॑तम् । य॒ज्ञस्य॑ । दे॒वम् । ऋ॒त्विज॑म् ॥ होता॑रम् । र॒त्न॒ऽधात॑मम् ॥" > my_text.txt
python -m shiksha_vedanga check jata my_text.txt --pada "अ॒ग्निम् । ई॒ळे॒ । पु॒रःऽहि॑तम् । य॒ज्ञस्य॑ । दे॒वम् । ऋ॒त्विज॑म् ॥ होता॑रम् । र॒त्न॒ऽधात॑मम् ॥"
python -m shiksha_vedanga rule RV-SK-REV-04
python -m shiksha_vedanga page
python -m shiksha_vedanga mcp
```

- `check` names the step, the word, what was expected and the rule at that place. The text may be the whole pāṭha or some units in a row, with । or ॥ or a new line between steps. It does not check spaces, commas and ऽ, and the rules named are those of the nearest join, so read them as a pointer.
- `page` starts a small page for the browser with the same two things. It answers only this computer.
- `mcp` is for AI tools and needs `pip install -e ".[mcp]"`. Its tools are `recite`, `check`, `rule` and `list_pathas`.
- `--mantra 1.1.1` can stand in place of `--pada` if `SHIKSHA_RV_CSV` points to the text. This is the better way: rules for particular mantras apply, and a saṃhitā is checked against the source itself.
- The first line `say` writes starts with `#` and says that the text was made by the cited rules and that no reciter has checked it (for pada, that it is a copy and unchecked). It goes with the text into a file; please leave it there. `check` skips every line that starts with `#`. The page and the MCP server give the same notice, and all of them list the open questions we know of. The Python functions give the bare text: if you pass that on, say how it was made.

To run the tests: `pip install -e ".[test]"`, then `pytest`. Tests that need the full text are skipped unless `SHIKSHA_RV_CSV` points to it; the text is not in this repository. The automatic tests on GitHub cannot run them either, and say which ones they left out. This README is written by `tools/readme.py`; the automatic tests fail if it is out of date.

## Where the rules come from

- The Ṛgveda-Prātiśākhya of Śaunaka comes first, then other works of the Ṛgveda tradition and printed recitation texts. Rules of other Vedas are not used.
- Every rule is listed with its source and how sure we are of it in [docs/rules.md](docs/rules.md). That file also says what is not settled.
- Output is "generated by the cited rules". It has not been certified by a reciter, and it does not replace learning from a teacher.

## Can AI models do this?

**One run each, rough counts.** These results are for Claude Sonnet 5.6 at medium effort and Gemini Helium at high effort. They are not about AI models in general, and they do not show which of the two is better: with one run each, a difference of an item or two means nothing. Three runs were planned; the project owner cut them to one, to save usage, before anything was scored. Sonnet had no tools or web access. Gemini's web search has no documented switch, so its logs were searched for tool use, and none was found. The engine and this test were built with Claude, which belongs to the same family as Sonnet.

| Model | Task | Question alone | With the word order and joining rules given |
|---|---|---|---|
| Claude Sonnet 5.6, medium | Write the pāṭha, all letters and svara right | 7 of 25 | 22 of 25 |
| Claude Sonnet 5.6, medium | Find and correct one planted mistake | 12 of 12 | 12 of 12 |
| Claude Sonnet 5.6, medium | Clear a text that has no mistake | 4 of 4 | 4 of 4 |
| Gemini Helium, high | Write the pāṭha, all letters and svara right | 7 of 25 | 21 of 25 |
| Gemini Helium, high | Find and correct one planted mistake | 12 of 12 | 12 of 12 |
| Gemini Helium, high | Clear a text that has no mistake | 4 of 4 | 4 of 4 |

- Without the rules, everything that either model got completely right is krama, jaṭā, śikhā or ghana (7 items for Sonnet, 7 for Gemini). Neither got any of the mālā, rekhā, daṇḍa, dhvaja and ratha items completely right.
- **Points of dispute, found after scoring; the scores are unchanged.**
  - राजंस्तम्: 3 of Sonnet's 18 failures without the rules, and 1 of Gemini's 18, differ from the page only here. This project itself rests the form on one printed pair of words.
  - इति॑ where the page has इति: 2 of Sonnet's 3 failures with the rules, and 2 of Gemini's 4, differ only here. The rules we gave would support इति॑.
  - Two kinds: in 2 of Gemini's failures without the rules, the answer is right for the other printed kind of the same pāṭha.
- The set is small: 21 of the 25 items are one mantra. The printed answers are online and may be in the training data.

The questions, raw answers, scoring and limits are in [`ai_test/`](ai_test/README.md).

## Credits

- The saṃhitā and padapāṭha text comes from [वेद.com](https://www.xn--j2b3a4c.com). Suspected typing errors are kept in a separate list, `shiksha_vedanga/corrections.tsv`, and only after the project owner approves them; the svara corrections were approved as one group. The source text itself is never changed.
- The printed recitation examples are from pp. 792-806 of the Ṛgveda-saṃhitā edited by Shripad Damodar Sātavaḷekar (Svādhyāya Maṇḍala, Aundh, 1940). They were typed from the page images and are in `tests/data/satavalekar_1940/`. This project claims no rights in that edition.
- [VedaWeb](https://github.com/VedaWebProject/vedaweb-data)'s padapāṭha (CC BY-NC-SA 4.0) was used only to compare doubtful places. None of its files are in this repository.
- Questions of tradition are decided by Abhinav Gahlaut, who owns the project.
- AI assistance: much of the code, the rule lists and the documentation was written with AI models (mainly Claude, with some use of Gemini), under Abhinav's direction.

## Later

The long-term aim is one engine for the Śikṣā and Prātiśākhya rules of all four Vedas. Today it covers only what is listed above.

## Licences

- **Code and documentation:** MIT, see [LICENSE](LICENSE). This does not cover the Vedic text quoted in them.
- **Vedic text and pāṭhas in this repository** (in the tests, lists, sheet and AI questions): CC BY 4.0, with the same credit as the corpus.
- **Corpus:** CC BY 4.0, see [LICENSE-CORPUS.md](LICENSE-CORPUS.md). Credit वेद.com for the source text and this project for the pāṭhas made from it. It is a [separate download](https://github.com/gahlautabhinav/shiksha/releases/tag/corpus-1). No reciter has checked it, so keep its `trust` column with the text.
