# Rules: the 11 pāṭhas of the Ṛgveda, Śākala śākhā

Version 1 covers the Ṛgveda, Śākala śākhā, and nothing else. Every rule below belongs to that Veda and śākhā; the prefix `RV-SK` in a rule id says so. Rules of other Vedas are not used.

The 11 structures in part 1 were shown one by one to the project owner and approved on 2026-12-22. The joining rules in part 2 come from the sources and have not been approved one by one.

## How to read this file

**Numbers.** `1 2 3` are the words of one half-verse in padapāṭha order, and `n` is the number of words in it. `12` means words 1 and 2 joined. `·` is a pause. `‖` ends a unit. `6=6` means the last word said with इति: राज्ञेति राज्ञा.

**Checked.** How each source was read:

| Mark | Meaning |
|---|---|
| **P** | Read on the page image |
| **T** | Read in machine-scanned text, not yet on the page image |
| **L** | Reported by research, source not opened yet |

A rule marked **T** needs its Sanskrit wording checked on the page image before its code is written. A rule marked **L** may not enter the code at all until its source is opened.

**Confidence.** High: a direct source and nothing against it. Medium: a source with a gap or a slip in it. Extension: our own completion of a printed pattern, not printed anywhere we know.

## Sources

| Short name | Work | Scan (archive.org id) |
|---|---|---|
| **RPr** | Ṛgveda-Prātiśākhya of Śaunaka, ed. and tr. Mangal Deva Shastri. Vol. 2, 1931: text with Uvaṭa. Vol. 3, 1937: English | `in.ernet.dli.2015.284197`, `dli.bengal.10689.21769` (vol. 2); `rgvedapratisakhy031599mbp`, `in.ernet.dli.2015.102426` (vol. 3) |
| **SAT** | Ṛgveda-saṃhitā, ed. S. D. Sātavaḷekar, 1940, pp. 792-808 | `rigveda-samhita-1940-s-p-satvalekar` |
| **JPK** | जटापटलकारिका, 16 verses, placed in the Śaiśirīya tradition by its first verse | sa.wikisource.org |
| **VV** | Vikṛtivallī, ed. Satyavrata Sāmaśramin, 1890 | `vikrtivalli` |
| **TH** | Jaṭāpaṭala, ed. G. Thibaut, 1870, pp. 11-13 only | `india.history.resource.71007` |
| **ST** | J. F. Staal, Nambudiri Veda Recitation, 1961 | `staal-nambudiri` |

RPr sūtra numbers follow Shastri's English volume. All RPr rules here were read in that volume's scanned text (**T**).

**Not used as evidence:** the प्रातिशाख्यज्योत्स्ना section in the 1870 Thibaut volume (pp. 37-53), whose examples are from the Vājasaneyi Saṃhitā. SAT also quotes Pāṇini and Kātyāyana to define saṃhitā, pada and krama; those definitions are not used here.

---

# Part 1. Order

The example is RV 10.97.22, 6 words in each half: 1 ओषधयः 2 सम् 3 वदन्ते 4 सोमेन 5 सह 6 राज्ञा, 7 यस्मै 8 कृणोति 9 ब्राह्मणः 10 तम् 11 राजन् 12 पारयामसि.

## Summary

| Id | Pāṭha | Order for a half-verse of 6 words | Unit | Source | Checked | Confidence |
|---|---|---|---|---|---|---|
| `RV-SK-ORD-01` | saṃhitā | 123456 | half-verse | SAT 792; RPr 2.1-2, 2.7 | P, T | High |
| `RV-SK-ORD-02` | pada | 1 · 2 · 3 · 4 · 5 · 6 | half-verse | SAT 792 | P | High |
| `RV-SK-ORD-03` | krama | 12 · 23 · 34 · 45 · 56 · 6=6 | half-verse | RPr 10.2, 10.9, 10.18; SAT 792 | T, P | High |
| `RV-SK-ORD-04` | jaṭā | 122112 ‖ 233223 ‖ 344334 ‖ 455445 ‖ 566556 ‖ 6=6 | half-verse | SAT 794; JPK 4 | P, T | High |
| `RV-SK-ORD-05a` | mālā (krama-mālā), **default** | 12 · 6=6 ‖ 23 · 65 ‖ 34 · 54 ‖ 45 · 43 ‖ 56 · 32 ‖ 6=6 · 21 | half-verse | SAT 795-796 | P | High |
| `RV-SK-ORD-05b` | mālā (puṣpa-mālā) | 12 · 21 · 12 · इति ‖ … ‖ 56 · 65 · 56 · इति ‖ 6=6 | half-verse | SAT 796 | P | Medium |
| `RV-SK-ORD-06` | śikhā | 1221123 ‖ 2332234 ‖ 3443345 ‖ 4554456 ‖ 566556 ‖ 6=6 | half-verse | SAT 797 | P | High |
| `RV-SK-ORD-07` | rekhā | 12 · 21 · 12 ‖ 234 · 432 · 23 ‖ 3456 · 6543 · 34 ‖ 45 · 56 · 6=6 | half-verse | SAT 798 | P | High for n = 6 |
| `RV-SK-ORD-08` | dhvaja | first krama step with last, second with last but one, … | whole mantra | SAT 799 | P | High |
| `RV-SK-ORD-09` | daṇḍa | 12 ‖ 21 · 12 · 23 ‖ 321 · … ‖ 654321 · 12 · 23 · 34 · 45 · 56 ‖ 6=6 | half-verse | SAT 800 | P | High |
| `RV-SK-ORD-10a` | ratha (dvicakra, one mantra), **default** | daṇḍa on both halves side by side | two equal halves | SAT 801-804 | P | High; round n-1 Medium |
| `RV-SK-ORD-11a` | ghana (second kind), **default** | 1221123321123 ‖ 2332234432234 ‖ 3443345543345 ‖ 4554456654456 ‖ 566556 ‖ 6=6 | half-verse | SAT 805-806; ST | P, T | High |
| `RV-SK-ORD-11b` | ghana (first kind) | 6=6 · 56 · 45 · 34 · 23 · 12 · 23 · 34 · 45 · 56 · 6=6 | half-verse | SAT 805 | P | High, one source |

## Pauses and continuous units

`RV-SK-PAUSE-01`. In **jaṭā, śikhā and ghana (second kind)** a unit is one continuous saṃhitā up to `‖`. Sandhi and svara run through the turning points. In SAT 794, `सोमे॑न॒, सोमे॑न` has its final न anudātta because of the udātta after the comma, and `समोष॑धय॒, ओष॑धय॒स्` loses its visarga before ओ. Checked: P. Confidence: High.

`RV-SK-PAUSE-02`. In **krama, both mālās, rekhā, dhvaja, daṇḍa, ratha and ghana (first kind)** there is a real pause after every part. Svara starts afresh and no sandhi crosses it. A reversed run such as 654321 is one part and is continuous inside. Source: SAT 792, 795-796, 798-805. Checked: P. Confidence: High.

`RV-SK-PAUSE-03`. No join crosses the end of a half-verse (RPr 10.18, stated for krama; SAT keeps it everywhere except the whole-mantra rekhā). Checked: T, P. Confidence: High.

## Each pāṭha for any n

Define the **krama list** of a half-verse: K(1) = 12, K(2) = 23, …, K(n-1) = (n-1)n, K(n) = n=n.

**Saṃhitā.** 1 to n joined. Each half-verse is joined on its own.

**Pada.** Each word alone, exactly as the padapāṭha gives it, with ऽ and इति where it has them.

**Krama.** K(1) · K(2) · … · K(n). Units of three or more words, and extra इति repetitions, are in part 2.

**Jaṭā.** For i = 1 to n-1: i, i+1, i+1, i, i, i+1 as one unit. Then n=n. Rule verse: अनुलोमविलोमाभ्यां त्रिवारं हि पठेत् क्रमम् ।

**Krama-mālā.** For i = 1 to n: K(i), then the mirror step M(i). M(1) = n=n, and M(i) for i > 1 is the reversed pair (n-i+2)(n-i+1). Rule verse: ब्रूयात्क्रमविपर्यासावर्धर्चस्यादितोऽन्ततः । अन्तं चादिं नयेदेवं क्रममालेति गीयते ॥

**Puṣpa-mālā.** Jaṭā's order with a pause after each part and इति after each unit, then n=n. SAT leaves the इति out in unit 11 of the example; we read that as a printing slip. SAT also reports that some reciters use इति to give the separate words after a join.

**Śikhā.** Each jaṭā unit with the next word joined on. The last pair has no next word and stays jaṭā. Then n=n. Rule: पदोत्तरां जटामेव शिखामार्याः प्रचक्षते ।

**Rekhā.** Group g (g = 1, 2, …) starts at word g and has g+1 words: say it forward, reversed, then its first pair. Continue while the whole group fits, that is while 2g ≤ n. If m groups fit, finish with K(m+1) to K(n). Rule verse: क्रमाद् द्वित्रिचतुष्पञ्चपदक्रममुदाहरेत् । पृथक्पृथग्विपर्यस्य लेखामाहुः पुनः क्रमात् ॥

- Printed: n = 6, and n = 12 as a whole mantra. Both fit this statement.
- **Extension:** every other n. The verse names groups of 2 to 5 words only, but the printed 12-word example goes on to 7, so no upper limit is applied.
- Named option `rekha-mantra`: the whole mantra as one run (SAT 798). It joins words across the half-verse.

**Dhvaja.** Join the krama lists of all half-verses of the mantra into one list D(1) … D(N). For i = 1 to N: D(i) · D(N+1-i). Words inside a step stay in forward order. Rule verse: ब्रूयादादेः क्रमं सम्यगन्तादुत्तारयेद्यदि । वर्गे च ऋचि वा यत्र पठनं स ध्वजः स्मृतः ॥ Named option `dhvaja-varga`: the same over a varga.

**Daṇḍa.** For r = 1 to n-1: K(1) · … · K(r) ‖ the run r+1 down to 1. Then K(1) · … · K(n-1) ‖ n=n. Rule verse: क्रममुक्त्वा विपर्यस्य पुनश्च क्रममुत्तरम् । अर्धर्चादेवमुक्तोऽयं क्रमदण्डोऽभिधीयते ॥

**Ratha.** Daṇḍa on several wheels at once: each step is said by every wheel in turn before the next step. Rule: पादशोऽर्धर्चशो वापि सहोक्त्या दण्डवद्रथः ।

- **Only for wheels with the same number of words.** Every printed example has equal wheels. For unequal wheels the status is **not established for the Ṛgveda**, and the engine must return that status, not a text. By a rough count about 1,790 of 10,299 two-part mantras have equal halves.
- **The last round is completed as in daṇḍa:** all krama pairs, the full reversed run, all krama pairs again, then the इति step. SAT p. 801 prints the pairs once and goes straight to the इति step, leaving out both the run and the repeated pairs. Pages 802, 803 and 804 print the full reversed run and the pairs again.
- Dvicakra ending: all krama pairs again, side by side, then n=n for each wheel.
- Named options:

| Id | Option | Wheels | Condition |
|---|---|---|---|
| `RV-SK-ORD-10b` | `ratha-dvicakra-two-mantras` | the same half of two mantras (SAT 802-803) | equal length |
| `RV-SK-ORD-10c` | `ratha-tricakra` | three pādas (SAT 804) | gāyatrī, equal length |
| `RV-SK-ORD-10d` | `ratha-catushcakra` | four pādas (SAT 804) | four-pāda mantra, equal length |

- In tricakra and catuścakra the ending goes pāda by pāda: the full krama of pāda 1 with its last word and इति, then pāda 2, and so on. Here the last word of every pāda gets इति.
- For two mantras SAT prints two ways of speaking together: all steps of one wheel and then the other (p. 802), or step by step (p. 803). We use step by step, as on p. 801.
- The pāda kinds need pāda boundaries, which the project's text does not mark (see part 4).

**Ghana, second kind.** For i = 1 to n-2: i, i+1, i+1, i, i, i+1, i+2, i+2, i+1, i, i, i+1, i+2 as one unit. The last pair is a jaṭā unit. Then n=n. For n = 6:

12 21 123 321 123 ‖ 23 32 234 432 234 ‖ 34 43 345 543 345 ‖ 45 54 456 654 456 ‖ 56 65 56 ‖ 6=6

Rule verse: शिखामुक्त्वा विपर्यस्य तत्पदानि पुनः पठेत् । अयं घन इति प्रोक्तः. ST describes the same order and the same ending for Aiyar reciters (T).

**Ghana, first kind.** K(n) · K(n-1) · … · K(1) · K(2) · … · K(n). K(1) is said once. Rule verse: अन्तात्क्रमं पठेत्पूर्वमादिपर्यन्तमानयेत् । आदिक्रमं नयेदन्तं घनमाहुर्मनीषिणः ॥

**Not in version 1:** pañcasandhi and ghana-vallabha, which SAT also prints. They are not among the 11.

## Short and unusual mantras

All of these are **extensions**.

- **n = 2:** jaṭā, śikhā and ghana are 122112 ‖ 2=2. The other formulas work unchanged.
- **n = 1:** 1=1 in krama and in every vikṛti.
- **Mantras with one or three parts:** each part that ends in a daṇḍa counts as a half-verse. The text has 159 with one part and 94 with three. A one-part mantra has no dvicakra ratha.

---

# Part 2. Joining

## Units longer than two words, and इति

| Id | Rule | Source | Checked | Confidence |
|---|---|---|---|---|
| `RV-SK-KRM-01` | These are passed over, so the unit runs on to the next word: a one-letter word except ओ; सु and स्म when cerebralized and followed by नः; a word split by another word, and the word that splits it; ईम् when its म् is lost; a word with a lengthened first vowel; स्कम्भनेन without its स्; the first words of इतो षिञ्चत and आवर्तमः; स्वसारम् and अस्कृत; एतन in वीरास एतन | RPr 10.3 | T | High for the list; the Sanskrit words need the page image |
| `RV-SK-KRM-02` | A word that follows a word with a lengthened first vowel is also passed over | RPr 10.4 | T | Medium |
| `RV-SK-KRM-03` | When three such causes meet, the Śākalas make a unit of four words. For two causes in a row the source gives only Gārgya's way: three words and again three. स्वसारम् अस्कृत with the words around it makes a unit of five | RPr 11.17-19 with Uvaṭa on 11.19; RPr 11.9 | T | High for three causes and for the five-word case. **Open:** two causes |
| `RV-SK-KRM-04` | When a word is repeated, drop the change that its earlier neighbour caused. When a unit ends, drop the change that the word after the pause would cause: असुर प्रचेतः, but प्रचेता राजन् | RPr 10.5, 11.44 | T | High |
| `RV-SK-KRM-05` | Everything else inside a unit is as in the saṃhitā | RPr 10.6 | T | High |
| `RV-SK-KRM-06` | Repeated passages (samaya) are joined as a whole. Stop on the first word of the samaya, then pass over it and stop on the two words after it | RPr 10.19, 11.24 | T | High for the rule. **Open:** which passages are samayas |
| `RV-SK-ITI-01` | After its unit, a word is repeated with इति if it: has ऽ in the padapāṭha; has इति in the padapāṭha; is a form of the roots दह् or दुह् with a changed first sound; has a lengthened first vowel; or has an internal change not caused by another word | RPr 10.7, 11.25 | T | High |
| `RV-SK-ITI-02` | The middle words of a unit of three or more are repeated with इति | RPr 10.8, 11.25 | T | High |
| `RV-SK-ITI-03` | The last word of a half-verse is repeated with इति | RPr 10.9, 11.25; SAT 792 | T, P | High |
| `RV-SK-ITI-04` | आ, when not nasalized and not the last word of a half-verse, is not repeated with इति. It starts the next unit instead: मन्द्रमा वरेण्यम् । आ वरेण्यम् । As the last word it is repeated by `RV-SK-ITI-03`: तनूष्वा । एत्या | RPr 10.10-11 with Uvaṭa; 11.34 | T | High |
| `RV-SK-ITI-05` | The form is word + इति + word, joined by sandhi, with ऽ shown only the second time: पुरोहितमिति पुरःऽहितम् | RPr 10.14, 10.16-17, 11.30-32, 11.61; SAT 802 | T, P | High |
| `RV-SK-ITI-06` | स्वः is not joined to the इति before it | RPr 10.17, 11.32 | T | Medium: the word is damaged in the scan |
| `RV-SK-ITI-07` | In the repetition these go back to the padapāṭha form: न् changed to a breathing or र्, long vowels, स् from visarga, retroflex sounds, contracted pragṛhya vowels, inserted sounds, र् from visarga before a voiceless consonant | RPr 10.20-22, 11.36-43 | T | High |
| `RV-SK-ITI-08` | Repetition to show an indistinct final letter is approved by some | RPr 10.15, 11.27 | T | Off by default |
| `RV-SK-ITI-09` | In a vikṛti the इति repetition of a word comes after the unit that starts with that word, not inside it | SAT 806: शतक्रतो इति शतऽक्रतो after unit 3 | P | Medium: few examples |
| `RV-SK-ITI-10` | In puṣpa-mālā the इति that stands alone after each group is written without svara. **Our guess, not in the source:** it ends the group and is not recited | SAT 796, which prints it without svara; followed by the owner's ruling, 2026-12-23 | P | High for the writing. **Open:** whether it is recited, and with what svara (reciter's sheet, item 34) |

## Reversed joins

| Id | Rule | Source | Checked | Confidence |
|---|---|---|---|---|
| `RV-SK-REV-01` | Forward joins follow krama. Reversed joins are made from the separate words (पदवत्) | JPK 4; SAT 794 | T, P | High |
| `RV-SK-REV-02` | ṣatva, ṇatva and lengthening that krama sandhi has are not made in the reversed join | JPK 5 | T | High |
| `RV-SK-REV-03` | Vowel sandhi such as kṣaipra is made in the reversed join | JPK 5, 10 | T | High |
| `RV-SK-REV-04` | अ is absorbed after ए and ओ in the reversed join: ईळेऽग्निं | JPK 12; SAT 802 | T, P | High |
| `RV-SK-REV-05` | Some pragṛhya words lose that status in the reversed join: उ, vocatives in ओ, and words like दम्पतीव. Other words in ई, ऊ, ए keep it | JPK 11; VV 13 with its commentary, p. 11 (इन्दो सूक्ताय: इन्दविन्दो) | T | Medium. Coded for उ and vocatives. **Open:** JPK reads त्र्यक्षरान्त where VV reads अक्षरान्त; TH verse 4 treats pragṛhya as in the saṃhitā |
| `RV-SK-REV-06` | **Choice between sources.** In a reversed join, a svarita made by vowel sandhi (praśliṣṭa, kṣaipra, abhinihita) is said without kampa: ही॑मे. A word's own svarita (jātya) keeps it: अ॒सु॒र्यं१॒॑ त्वे. **The other reading:** TH verse 8 seems to give all svaras as in krama, kampas included: ही॒३॒॑मे | JPK 13; VV 15, p. 13. Against: TH verse 8, p. 12 | T | Medium. Owner's ruling, 2026-12-23. A turn, where a word meets itself (अ॒भ्य॑भि), is treated the same way; the ruling does not name it. Corpus rows it touches carry `rule-choice`, and the reciter's sheet asks about it |
| `RV-SK-REV-07` | A unit of three, four or five words is said forward, fully reversed, and forward: वायवायाहि याह्यावायो वायवायाहि | VV 9 with its commentary, p. 8; JPK 7; TH verses 2 and 4 | T | Medium. Coded for jaṭā only |
| `RV-SK-REV-08` | At a samaya, turn the first word with the simple form. A samaya is not entered without its first step | JPK 8-9 | T | **Open:** exact reading |
| `RV-SK-REV-09` | Vocative ओ before a vowel other than अ becomes अव् in the reversed join | TH verse 10, p. 12; VV 13, p. 11 | T | Medium |
| `RV-SK-REV-10` | In a reversed join न् before त् becomes ंस्: राजन् + तम् gives राजंस्तम्. In natural order the Prātiśākhya has this only for listed words | SAT 795, 796, 804 | P | Low: one pair of words. **Open** for all others |

## Sandhi

These are the RPr rules in outline. The word lists stay in the source and are entered in P2, each with its sūtra number.

| Id | Rule | Source |
|---|---|---|
| `RV-SK-VOW-01` | Two like simple vowels become the long vowel. अ/आ + इ/ई → ए; + उ/ऊ → ओ; + ए/ऐ → ऐ; + ओ/औ → औ (praśliṣṭa) | RPr 2.15-20 |
| `RV-SK-VOW-02` | A simple vowel other than अ/आ becomes its semivowel before an unlike vowel (kṣaipra) | RPr 2.21-23 |
| `RV-SK-VOW-03` | Before a vowel, unrhotacized visarga after a long vowel, and ऐ and औ, give आ; visarga after a short vowel, and ए and ओ, give अ | RPr 2.24-30 |
| `RV-SK-VOW-04` | व् is inserted after the अ or आ that comes from ओ or औ, before a vowel that is not labial | RPr 2.31 |
| `RV-SK-VOW-05` | अ/आ become अ before ऋ | RPr 2.32 |
| `RV-SK-VOW-06` | Before अ, ए and ओ stay and अः becomes ओ. अ is absorbed at the start of a pāda, and inside a pāda under the listed conditions and in the listed words (abhinihita) | RPr 2.33-50 |
| `RV-SK-VOW-07` | Pragṛhya vowels stay unchanged before इति and before vowels, with the listed exceptions | RPr 2.51-56 |
| `RV-SK-VOW-08` | Listed hiatuses, nasalized hiatuses and irregular joins | RPr 2.57-78 |
| `RV-SK-CON-01` | A first-class stop becomes the third before a voiced consonant and the nasal before a nasal. In joins to a vowel it becomes the third | RPr 2.10, 4.2-3 |
| `RV-SK-CON-02` | Initial ह् after such a stop becomes its fourth, on the authority of Śākalya's father | RPr 4.5 |
| `RV-SK-CON-03` | म् becomes the nasal of a following stop, the nasal semivowel before य् ल् व्, and anusvāra before र् and breathings | RPr 4.6-7, 4.15 |
| `RV-SK-CON-04` | Changes of त् and न् before palatals and ल्. After the resulting ञ् or च्, initial श् becomes छ्. Śākalya does not make this last change (4.13), but **the default is छ्**, because the project's text always writes it: ञ्छ 61 times and ञ्श or च्श never in the development part. SAT 806 also has उदुच्छतक्रतो | RPr 4.4, 4.8-13 |
| `RV-SK-CON-05` | Inserted क्, त्, च् are the teaching of some. **Default: only त् between न् and स् is inserted,** because the project's text writes it so (न्त्स 242 times, न्स 3 times in the development part). The others are off | RPr 4.16-19 |
| `RV-SK-CON-15` | Visarga becomes स् or ष् before क् and प् in compounds and in the listed words | RPr 4.41-64 |
| `RV-SK-CON-12` | Final ङ् and न् after a short vowel are doubled before a vowel | RPr 6.15 |
| `RV-SK-CON-13` | सः, स्यः and एषः lose their visarga before a consonant | RPr 2.8, 2.11-12 |
| `RV-SK-CON-14` | Initial छ् becomes च्छ् after a short vowel, and after the long vowel of मा and आ | RPr 6.3, 6.13 |
| `RV-SK-CON-06` | Before a voiced consonant, unrhotacized visarga after a long vowel gives आ; after a short अ, ओ. Rhotacized visarga gives र्; before र् it is lost and a short vowel is lengthened | RPr 4.24-30 |
| `RV-SK-CON-07` | Visarga before a voiceless consonant becomes the matching breathing, or may stay before a sibilant. It stays before क् ख् प् फ् except in the listed words. **Default: it stays before a sibilant,** because the project's text writes it so (about 3,500 places against 7, whole text) | RPr 4.31-35, 4.38-64 |
| `RV-SK-CON-10` | Before a sibilant that is followed by a voiceless consonant, visarga is dropped. **Open:** the project's text mostly keeps it (182 places in the development part) but sometimes drops it. Default: it stays; the exam report counts these places separately | RPr 4.36 |
| `RV-SK-CON-11` | Between two vowels ड् becomes ळ् and ढ् becomes ळ्ह्. This also holds in reversed joins | RPr 1.52; JPK 10 |
| `RV-SK-CON-08` | न् is lost, or becomes र् or a breathing, under the listed conditions, and the vowel before it is nasalized | RPr 4.65-80 |
| `RV-SK-CON-09` | Listed insertions and irregular joins | RPr 4.83-98 |
| `RV-SK-RTR-01` | ṣatva under the listed conditions. | RPr paṭala 5 |
| `RV-SK-RTR-02` | ṇatva under the listed conditions. | RPr paṭala 5 (T) |
| `RV-SK-LEN-01` | Lengthening of finals and initials, by metre and in the listed words | RPr paṭalas 7-9 (T) |

Except where marked L, these were read in the scanned text (**T**), and confidence is high for the general rules. Which visargas are rhotacized is given in RPr 1.76-103 (T).

**Status of the code (`shiksha_vedanga/sandhi.py`).**

- The general rules were coded from the scanned text (**T**). The sūtras behind the code and the lists (RPr 1.75-103 and paṭalas 2-5 and 7-9) were then compared with the page images of vol. 2 by Claude on 2026-12-22, as were the sūtra lines of 6.1-29. **Exceptions:** book pages 168-169 are missing from that scan, so 5.5-11 rest on the page image of the English volume and the scanned Sanskrit text. RPr 17 was read in the scanned text; only the sūtra lines of 17.22-39 were looked at on the page.
- **Word lists** are in `lengthening.tsv` (paṭalas 7-9, 1,000 entries) and `joins.tsv` (paṭalas 1, 2, 4 and 5, 684 entries), each entry with its sūtra. The rhotacized visargas of RPr 1.78-103 are in `sandhi.py`, and those that depend on one neighbouring word are in `joins.tsv`. 1.87 (स्तः in a प्रागाथ) is entered only for hymn 8.3, which Uvaṭa quotes, because how far the word reaches is not settled.
- **How the lists were made.** An AI model (Gemini, through Antigravity) copied them from the scanned text of vol. 2 (**T**), without being shown the exam's mistakes. A script accepted an entry when the word stands at the scan line given, or in the example that Uvaṭa quotes. Another 93 entries rest only on the example quoted with them. They were read one by one by a second AI model (Claude), which corrected six misread words from the scan or the quoted verse and left out one. About 230 entries were left out at first, as unreadable, not yet coded, or in need of the seer of the hymn. In a few places the project's own development text also served to confirm a quoted example.
- **Second round, 2026-12-22.** Claude went through the exam's remaining letter mismatches on the development part, looked for the sūtra behind each group in the scanned text, and coded it only when one was found. So the choice of what to read was guided by the exam, although every entry has its sūtra. It added the list of 8.1, sūtras of paṭalas 2, 4 and 5 that had been left out, and the entries for the hymns of one seer (7.41, 7.55, 8.22, 8.26). It also corrected mistakes in the first round: चकृम misread as चक्रम (8.15, 8.19), conditions that had been dropped (7.15, 7.17, 7.26, 7.37), and lengthening before a conjunct, which 7.33 excludes for the later sūtras too when the following word is not named. Where no sūtra was found, the mismatch stays.
- **Third round, 2026-12-22.** List words that never occur in the padapāṭha of the development part were looked up. About 60 were in joined spelling or misread, and were put right from the verse that the commentary quotes. Conditions the first round had dropped were restored in paṭala 9: सदन only at the end of a pāda (9.39), पुरुष at the end of a half-verse (9.40), उषस् at the end of a pāda of eleven (9.42), and all forms of a word where the sūtra says प्रवाद. In 2.37 the bare words अयः and अवः do not count, as Uvaṭa's counterexample अवो अद्या shows. The last word of 9.32, read रारप in the scan, is taken as रार-, which 9.34 and the exceptions in 9.43-45 require.
- **Fourth round, 2026-12-22: the check on the page images.** Misread or missing words and conditions in the lists were put right, and conditions that had not been coded were added. Among them: स्थ in 5.12 (आपो हि ष्ठा), which the scanned text had lost; सु before नः after ए (5.8); अ or आ kept apart and nasalized before ए or ओ at the start of a pāda (2.62); -आवः before a light syllable (2.36); नॄँः before प (4.78-79); वः, अवः and आवः with र् after वि or अप in the same pāda (1.99-100). The page was read against the lists in order, but a changed reading was also tried in the exam, and six slips of our own were found that way. The review after this round added 5.29, 5.48 and 5.50, which had been missed or had no effect. **Not coded:** 2.78, the compounds split by another word (शुनश्चिच्छेपम्, नरा वा शंसम्, नरा च शंसम्).
- **Fifth round, 2026-12-22: sorting the remaining mismatches.** Faults of our own that this brought out were fixed where a sūtra settles them. The pāda division now weighs the metres of RPr 16 for the whole stanza, and places the आ of 2.61 at the end of a pāda. Words shown with इति are now lengthened inside (paṭala 9; पुरूवसो), as is मक्षु in a compound (7.5). ळ becomes ड before a semivowel (1.52, वीड्वङ्गः). 5.22 needs a real र्, so प्रातःसावे keeps its स्. Conditions of 2.75, 2.77, 4.42, 4.45, 4.49, 4.69-71, 5.1, 5.18, 5.32, 5.40, 5.46, 5.47, 5.57, 5.60, 7.15 and 7.33 were corrected. 2.78 (नरा वा शंसम्) is still not coded.
- **Sixth round, 2026-12-22: faults that looked like typing errors.** The owner saw that सः in RV 10.68.9 is right as typed, and asked for सोषाम् and सेमभि to be checked. Two entries of ours had been misread: 2.68 has सः ईम् before अभि (not इम्), and 2.69 has सः उषाम् (not एषाम्). The page image of vol. 2, pp. 99-101, settles both, and Uvaṭa quotes RV 9.74.7 and 10.68.9. The wrong एषाम् had also spoilt RV 10.88.8. A search for verses that match without the lists but not with them brought out one more: by 1.102 प्रयन्तः has a real र् only as the divided word प्रऽयन्तः (1.76.4), not in उपऽप्रयन्तः, which is Uvaṭa's counterexample (1.74.1; so also 9.22.5). One correction (9.74.7 सः to सा) was taken back. The remaining suspected errors were then checked against our own rules before showing them to the owner. That brought out seven more faults of ours, each settled by the sūtra or by the verse the commentary quotes: अबिभः misread as अभिभः (1.85, RV 10.69.10); स्वः as the last member of a compound has no real र् (1.94); क आसतः, not कः (2.76, 5.12.4); ककुद्मान् (4.22, 10.8.2); 4.73 keeps न् only before vowels; पुरुषन्ति before any ending (5.30, 9.58.3); ङ् is doubled after ऋ too (6.15, 10.108.3).
- **Seventh round, 2026-12-22: the metre of the hymn.** 17.25 names प्राय, what prevails, as the strongest means of finding the pādas, and Uvaṭa's example is a pāda of 10 syllables (1.61.12) that counts as 11 among triṣṭubhs. The engine had looked only at the stanza. It now also weighs whether pādas of 8, or of 11 and 12, prevail in the hymn. The occasion was पुरू सहस्रा in 10.23.5 (7.33). That प्राय reaches over the whole hymn is our reading. **The weight given to the hymn's metre (2.5) was chosen by testing on the development part**, from three values tried (1.5, 2.5 and 3.5); no sūtra gives a number. Another way, weighing by the difference in syllables within the stanza, was tried on the same part and dropped. The hold-out report says so too. Compared with the same code without it, 29 half-verses more match in letters and 9 no longer do, mostly stanzas in another metre than their hymn. About 28 half-verses that had been sorted as irregular words were in fact this fault, so the irregular words that remain may hide more.
- **What remains, 2026-12-22.** 886 half-verses of the development part, with the owner's corrections, do not match. In 384 the letters differ: 19 through known faults of ours (16 in dividing the pādas, 2 for 2.78, 1 in the loader), 177 through irregular words or lengthenings without a source, 184 through another spelling in the source text, and 4 through suspected typing errors in the source, which the owner has left as typed or which are only spelling. In 502 only the svara differs; these are not sorted further. A half-verse with several differences is counted once. The sorting was done by script and by an AI model, with VedaWeb's texts as a cross-check; it is not a proof. VedaWeb's padapāṭha repeats nearly all the typing errors that the owner has confirmed, so it is not an independent witness for a doubtful word.
- **What the hold-out showed, 2026-12-23.** The score is in `docs/holdout.txt`: joins 98.64% letters and 97.62% with svara, half-verses 92.93% and 87.97%, below all four targets. In a random sample of 100 of its 743 mismatches, 22 are our fault: 14 because maṇḍala 4 writes ऊम् इति for ऊँ इति, which the engine does not read; 6 through a wrong pāda division; 1 because 4.84 (अधि श्चन्द्रम्, 8.65.11) is coded only inside compounds; and 1 because ससाह (9.50) is misspelt in our list. The last also explains 5.25.6 in the development part, which had been sorted as an irregular word; others there may be our faults too. 63 are suspected typing slips, 11 another spelling, 2 irregular, 2 undecided (`docs/holdout_sample.tsv`). **Mended post-hold-out:** ऊम् इति, 4.84 (पुरु, पृथु and अधि as separate words) and 9.50, both checked on the page image. The score after this is kept apart in `docs/post_holdout.txt` and never replaces the hold-out score. The wrong pāda divisions remain.
- **Weight of the lists.** Development part, as typed: with all exceptions 99.37% of joins and 94.65% of half-verses match in letters; without the word lists 96.74% and 78.35% (`--no-exceptions`, which also empties the four word sets kept in the code: about 1,760 entries in all). Single words named inside the functions of `sandhi.py` stay in the second figure, so it is still a little too high.
- **Metrical lengthening** (RPr 8.36-40) is coded as a general rule: a short final vowel is long as the 8th or 10th syllable of a pāda of 11 or 12, and as the 6th of a pāda of 8, before a light syllable, except in the words of 8.41-47.
- The text does not mark pādas, which many sūtras need. The engine finds them from the padapāṭha alone, by RPr 17: no unaccented word except उ begins a pāda (17.27, exceptions 17.31-35; Uvaṭa calls this the strongest means), then the prevailing metre of the stanza and of the hymn, then rhythm (17.25-26, 17.39), with missing syllables resolved (17.22-23, 8.40). The second means of 17.25, the sense, is not used, and the relative weights of the rest are our own choice, made while looking at the development part; they are added up, not applied strictly in the order of 17.26. The weight of the hymn counts for every pāda, so in a mixed hymn it slightly favours fewer pādas. When two divisions cost the same, the first is taken, which is arbitrary: taking the last instead changes 26 half-verses, 13 for the better and 13 for the worse. Where the half-verses end is known from the saṃhitā; nothing else of it is used. One pāda end that Uvaṭa gives, after जग्मुषीरा in 1.122.14, the engine places elsewhere. Divisions are therefore good guesses, not certain.
- उ written ऊँ इति is the particle उ in the saṃhitā (RPr 1.75).
- A pragṛhya ओ is that of a vocative, which joins normally (RPr 2.53), or that of a word fused with उ, such as अथो, which stays. The padapāṭha does not tell them apart. The two kinds have a source: RPr 1.68 (vocative), 1.69-70 (every other ओ), 2.52 (they stay before a vowel) and 2.53 (the vocative does not). Which word is which has none. The project decided it by meaning, for 25 words of the development part (`WITH_U` in `sandhi.py`; 157 places, beside 390 of vocatives). Without this list 9 half-verses fewer match in letters, as typed (94.60% instead of 94.65%). A word of this kind that occurs only in the hold-out is treated as a vocative.

## Svara

| Id | Rule | Source | Checked | Confidence |
|---|---|---|---|---|
| `RV-SK-SVR-01` | Every part that follows a pause gets its svara from its own words only | RPr 11.44, 11.54-57; SAT 795-805 | T, P | High |
| `RV-SK-SVR-02` | An anudātta syllable after an udātta becomes svarita, unless an udātta or svarita follows | RPr 3.17 | T | High |
| `RV-SK-SVR-03` | Anudātta syllables after a svarita are pracaya (unmarked), except the one just before an udātta or svarita, which stays anudātta | RPr 3.19, 3.21 | T | High |
| `RV-SK-SVR-04` | When two vowels join and one is udātta, the result is udātta. Svarita + anudātta gives svarita | RPr 3.11-12, 3.16 | T | High |
| `RV-SK-SVR-05` | Udātta + anudātta gives svarita only in short इ + short इ, in kṣaipra and in abhinihita (Śākalya) | RPr 3.13 | T | High |
| `RV-SK-SVR-06` | Kampa: a jātya, abhinihita, kṣaipra or praśliṣṭa svarita is lowered at its end before an udātta or svarita | RPr 3.34 | T | High |
| `RV-SK-SVR-07` | Svara across ऽ is as if joined, except in compounds with two udāttas | RPr 3.24-26 | T | High |
| `RV-SK-SVR-08` | Vyāḷi's rule for anudātta inside the इति repetition | RPr 3.23 | T | Medium |
| `RV-SK-SVR-09` | Words keep their own padapāṭha svara when the order changes. Verbs are not re-accented by position | TH pp. 11-12 | L | Consistent with every SAT page read |

---

# Part 3. Differences found inside the print

SAT is a printed book with slips. These were seen on the page images. They matter when an engine output is compared with it.

| Page | What is printed | What we follow |
|---|---|---|
| 794 | ओष॑धय॒स् सं in jaṭā, but ओष॑धय॒ः सं on pp. 792-805. RPr 4.32-34 allows both | visarga |
| 795 | the last पारयामसि is numbered 11 | 12 |
| 796 | no इति in puṣpa-mālā unit 11; समोषधय॒ः with a final anudātta before a pause, but without it on p. 795; राजँ॒स्तं without the first anudātta, but रा॒जँ॒स्तं on p. 795 | इति in every unit; no anudātta mark before a pause; रा॒जँ॒स्तं |
| 798 | in the half-verse rekhā: सं व॑दन्ते॒ ‖ once, सं व॑दन्ते ‖ once; in the 4-word group the last part has वदन्ते सोमे॑न without the anudātta under न्ते that the same words have at the start of the line | no anudātta before a pause; anudātta before सोमे॑न |
| 801 | in the last ratha round the pairs are said once, with no full reversed run and no repeated pairs | both included, as on pp. 802-804 |
| 804 | कर्माणि॒ विष्णोः॑ once without the svarita, but कर्मा॑णि॒ two lines below | कर्मा॑णि॒ (owner's ruling, 2026-12-23: a printing slip) |
| 805 | व॒द॒न्ते॒ सं after सं व॑दन्ते in a continuous unit, but वदन्ते॒ सं on pp. 794 and 797 | the second |
| 806 | ये॒मि॒र॒ इति॑ येमि॒रे॒, but on pp. 792-805 unaccented syllables after इति॑ have no mark (पा॒र॒या॒म॒सीति॑ पारयामसि) | ये॒मि॒र॒ इति॑ येमिरे (owner's ruling, 2026-12-23: a printing slip, by the rule seen in प॒श्य॒तेति॑ पश्यत on p. 804) |

The list may not be complete. Anusvāra for a nasal inside words (वदंते, इंद्रस्य, गायंति) and राजंस्तं beside राजँस्तं are spelling habits of the print, not slips.

# Part 4. Open questions

None of these blocks P1. All that touch joining must be settled or marked in P2.

1. Ratha for halves of unequal length: no Ṛgveda source found. Also: SAT 802 prints a first way of the dvicakra ratha, where each mantra's forward steps are said together before the two reversed runs. The code has only the second way (SAT 803).
2. Samaya: a list of the repeated passages, and whether the project's padapāṭha gives them in full.
3. JPK 7, 8, 9 and 16: exact readings, from a printed edition.
4. JPK says पदवत् for the reversed join in verses 4 and 6 but क्रमवत् in verse 10. Our working reading: क्रमवत् covers vowel sandhi (`RV-SK-REV-03`), and पदवत् covers the rest.
5. Which pragṛhya words, besides उ and vocatives, lose their status in reversed joins. Also: after a vowel, उ keeps its hiatus by RPr 2.56 (स्तोमास उ उदु), and the code follows that in reversed joins too; `RV-SK-REV-05` could be read against it.
   Units of three or more words are coded for krama and jaṭā. No Ṛgveda source read so far gives them for the other vikṛtis, which use two-word steps. The words split by another word (RPr 2.78: 5.2.7, 10.64.3, 9.86.42) are not coded.
6. How इति repetitions are placed in mālā, rekhā, dhvaja, daṇḍa and ratha when a compound falls inside a half-verse. SAT 802-803 shows it for ratha only.
7. Pāda boundaries. Absorption of अ, loss of न्, ṣatva and several hiatus rules depend on them, and the project's text does not mark them. They must be worked out from metre and syllable counts in the padapāṭha, never by looking at the saṃhitā that the exam compares with.
8. Two causes in a row in krama (`RV-SK-KRM-03`). Kampa in reversed joins is decided (`RV-SK-REV-06`), but a reciter should confirm it.
9. JPK 14-15, on svara in इति repetitions and in words with two udāttas, is not yet used.
10. Most rules in part 2 still need an example with its place in the Ṛgveda. Each gets one before its code is written.
11. VV 14 also speaks of kampa being dropped in nine places in forward order (नवधा कम्पलोपनम्), and its commentary seems to exempt words such as ते अग्रेपाः from the absorption of अ in reversed joins. The scan is too poor to read the list, so neither is coded.
