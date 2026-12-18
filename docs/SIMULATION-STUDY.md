# A paired synthetic calendar-extraction pilot with one local vision model: typed, handwriting-font and degraded renderings

**Edition simulation-1.1, 21 November 2026.** This is an editorial revision of the report released with simulation-2026-11-03. The frozen inputs, model observations, scores and prespecified results are unchanged. The changes are listed in RELEASE-NOTES.md.

Concept and scope: Galen Coulter-Ledbetter. Software implementation, execution analysis and report drafting: AI-assisted (section 9). This statement does not claim human participation in the generated dataset.

## Abstract

**Purpose.** To measure how one local vision-language model converts fictional monthly availability calendars into a strict structured record, and how the result changes between typed, handwriting-font and degraded renderings of the same calendar.

**Design.** Twelve latent calendars, selected with seed 2026110301, were each rendered three ways: typed, in one of four handwriting fonts, and as a degraded copy of the handwriting-font image. This gave 36 images and 354 date cells per condition. One local model received each image once with the same prompt. The primary endpoint was exact calendar recovery: strict valid JSON, the correct month, every date's status and note, and the exact global notes. A response that failed the output contract received no cell credit.

**Results.** All 36 scheduled first observations were collected. Exact recovery was 4/12 typed, 3/12 handwriting-font and 3/12 degraded. Fifteen of the 36 responses failed the strict output contract and count as primary failures. Fourteen of these returned the calendar's printed codes (NOC, X, A) where the contract required status words, and one omitted a date. These are output-contract failures; they do not by themselves establish whether visual extraction was also wrong. In a post hoc descriptive analysis of the 21 responses that passed the contract, 607 of 618 statuses (98.2%) and all 105 non-empty day notes were correct, and no unavailable day was returned as available. The flip counts of the 15 invalid responses are unknown.

**Interpretation.** The endpoint combines visual extraction, interpretation of the legend, note transcription and contract compliance. In this design the largest recorded failure class was contract compliance, and the design does not separate visual reading from contract compliance in the rejected responses. Handwriting fonts are not natural handwriting. Twelve constructed calendars and one model cannot support population, cross-model or clinical claims.

## 1. Purpose, audience and research questions

Staff availability is often written on paper calendars with marks, codes and short notes. A tool that turns a photograph of such a calendar into structured data could save transcription time, but only if it keeps every mark and note. This pilot asks how one local model performs on that task under controlled, fully synthetic conditions. It is written for readers who evaluate document-extraction tools before any real-world use, and for readers interested in how evaluation reports handle invalid model outputs.

### Research questions

1. Under a strict output contract, how often does the model recover a complete fictional calendar exactly from typed, handwriting-font and degraded renderings of the same latent calendar?
2. Within each latent calendar, how do exact recovery and credited status accuracy differ between the three renderings?
3. When a response passes the contract, how accurate are its statuses and notes, and does any unavailable day become available?

Question 3 was a prespecified secondary summary for flips. The status and note accuracy among contract-passing responses (section 6.3) was added after the outcomes were observed and is labelled post hoc.

**Contribution.** The pilot provides (a) a frozen, hash-bound, paired synthetic dataset with a strict scorer and focused tests, released with all raw model text; (b) one observed result for one local model, in which output-contract failures were the largest failure class; and (c) a worked example of reporting invalid responses as failures while limiting flip counts to scorable responses. We do not claim that the design is new. We did not run a systematic literature search (section 2).

## 2. Related work

This section places the design. It is not a systematic review. Each source was read at abstract or bibliographic-record level on 21 November 2026; full texts were not read.

Large multimodal models are evaluated on text-in-image tasks in broad benchmarks. OCRBench, for example, reported weaknesses of such models on handwritten text among other categories [1]. Natural handwriting datasets such as the IAM database collect writing from many people; its 2002 description reports 1,066 forms from about 400 writers [2]. This pilot uses four handwriting fonts instead. Fonts give exact gold labels and permit full release, but they do not reproduce writer variation, so the results do not transfer to natural handwriting.

Structured output is a separate source of error. A study of format restrictions found lower reasoning performance when models were required to answer in formats such as JSON, and larger declines with stricter constraints [3]. This pilot used one constrained prompt and no free-form arm, so it cannot test whether the constraint itself reduced accuracy. It reports the contract failure rate as observed.

The analysis follows two standard choices. Wilson intervals are recommended for binomial proportions at small sample sizes [4]. Resampling whole clusters is a recognized way to bootstrap clustered data [5]; here the cluster is the latent calendar.

## 3. Design and data

Twelve latent calendars were selected with fixed seed 2026110301 from years 2024–2032, stratified to include three months each with 28, 29, 30 and 31 days. Each latent calendar produced a typed control, a handwriting-font image and a degraded version of that same handwriting-font image: 36 images containing 354 date cells per condition and 1,062 rendered date cells overall. Conditions are paired by latent calendar. Padding cells are not dates and are never scored as dates.

Each calendar contains all six allowed availability statuses, five invented day notes and two invented global notes. A visible legend defines blank marks as NOT_SPECIFIED. An X means UNAVAILABLE. There are no real staff, patient records, personal signatures or real staffing decisions. Patrick Hand, Caveat, Kalam and Handlee were each assigned to three calendars. Font binaries, licenses and source hashes ship with the dataset; typed text uses bundled DejaVu Sans. Calendar geometry is constant across typed and handwriting-font conditions. Font size and per-mark jitter are part of the composite handwriting-font rendering condition, so the comparison does not isolate font shape alone.

The degraded image is derived from the matched handwriting-font image, with reduced resolution, contrast, slight blur and a small rotation. It represents those fixed synthetic image transformations; it does not claim to reproduce the distribution of real phone photographs. Exact transformation parameters, source bytes and all generated inputs are hash-bound by FREEZE.json. No outcome-driven fixture adjustment or prompt tuning is allowed.

## 4. Model procedure

Orca controller execution supplies one image and the identical extraction prompt per request. Opaque request identifiers and randomized order do not expose condition, latent month or gold labels to the model. The gold and pairing manifest remain outside model requests. The prompt states the legend codes and their required status words (A=AVAILABLE, AM=AM, PM=PM, NOC=NIGHT, X=UNAVAILABLE) and states that a blank mark means NOT_SPECIFIED, not AVAILABLE. The prospective contract requests temperature zero and an output limit of 4,096 tokens. Unsupported settings must be disclosed. The first observation is primary; failures and truncation are retained, and any retry is a separately recorded deviation.

Table 1. Model and runtime identification, as recorded in EXECUTION-SUMMARY.json and EXECUTION-SETTINGS.json.

| Item | Recorded value |
|---|---|
| Provider model label | `unsloth/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF` |
| Model snapshot | `b738967d6da3441a7d1c71fcec15e49e32e16ecd` |
| Weights SHA256 (BF16) | `800116a575a514f9e45213e48d3037b0a42b2530d9e545be8699b9967df9da10` |
| Vision projector SHA256 | `6bc77b7ac2b62cf61bc86757605e45e39f6345373f0a6b76cc5b1ed97f2e233e` |
| Requested settings | temperature 0; at most 4,096 output tokens; 600-second timeout per request |
| Recorded load metadata | 32,768-token context; q8_0 KV cache; one parallel slot; dflash drafter active; vision enabled |
| Not recorded | every effective sampler setting as echoed by the endpoint; engine build identifier; hardware model |
| Timing | 212.27 seconds summed native generation-step time over 36 timed observations; not total study wall time |

All 36 scheduled first observations were collected. Outcome counts: `{"response": 36}`; finish reasons: `{"stop": 36}`.

## 5. Scoring and analysis

Primary success is exact calendar recovery: strict valid JSON, correct month, every true date/status/note and the exact ordered global-note list. The schema refuses duplicate keys, nonfinite numbers, unsupported statuses, impossible dates, padding dates, missing fields and extra fields. Notes are compared exactly without trimming or case folding. Invalid, missing, refused, truncated or wrong-month responses fail the primary endpoint and receive no secondary cell credit. Critical flips are counted in scorable responses; unscorable responses have an unknown flip count, not a claim of safe zero errors.

Secondary summaries include exact status and note accuracy, note-bearing-date accuracy, strict schema validity and unavailable-to-available flips. Calendar clusters, not individual cells or repeated renders, are the independent units. Per-condition exact-calendar fractions have Wilson 95% descriptive intervals [4]. Three within-calendar comparisons use handwriting-font minus typed, degraded minus handwriting-font and degraded minus typed. Mean paired differences in exact-calendar success and status accuracy have deterministic 95% percentile bootstrap intervals from 10,000 resamples of the 12 calendar clusters [5]. These intervals describe this small convenience design; they do not establish population-wide coverage or clinical reliability. Degenerate intervals are identified.

## 6. Results

### 6.1 Prespecified results

All 36 scheduled first observations remain in the analysis. Strict calendar success requires the complete date/status/note/global-note contract, so a response can preserve every status yet fail exact recovery because a note differs.

Table 2. Results by condition. Credited counts give zero credit to invalid calendars.

| Condition | Exact calendars /12 | Wilson 95% descriptive interval | Credited statuses /354 | Credited note-bearing dates /60 | Unscorable calendars |
|---|---:|---:|---:|---:|---:|
| typed | 4/12 | 13.8%–60.9% | 203/354 | 35/60 | 5 |
| handwriting-font | 3/12 | 8.9%–53.2% | 231/354 | 40/60 | 4 |
| degraded | 3/12 | 8.9%–53.2% | 173/354 | 30/60 | 6 |

![Paired rendering results](../simulation/results/paired-results.png)

Figure 1. Left: exact-calendar fractions and Wilson 95% descriptive intervals, denominator 12 per condition. Right: each line follows one latent calendar; dark diamonds show the mean status fraction across 12 calendar clusters. Failures receive zero recovery. Cells and repeated renders are not independent samples. The figure is reproduced unchanged from simulation-1.0.

Table 3. Paired within-calendar differences.

| Paired comparison | Exact-calendar difference, percentage points [95% descriptive interval] | Mean status difference, percentage points [95% descriptive interval] |
|---|---:|---:|
| handwriting-font minus typed | -8.3 [-25.0, 0.0] | 7.5 [-2.5, 25.0] |
| degraded minus handwriting-font | 0.0 [-25.0, 25.0] | -16.4 [-41.4, 0.6] |
| degraded minus typed | -8.3 [-25.0, 0.0] | -8.9 [-26.1, 0.0] |

There were 26 non-exact calendars. Extraction-failure categories: `{"invalid_json_or_schema: status": 14, "invalid_json_or_schema: date set does not equal actual month": 1}`. The row-level status/note differences and failed-response categories are preserved in ERRORS.json; all raw assistant text is available with provenance hashes.

Typed: 0 unavailable-to-available flips in scorable responses; 5 unscorable calendars whose flip counts are unknown. Handwriting-font: 0 unavailable-to-available flips in scorable responses; 4 unscorable calendars whose flip counts are unknown. Degraded: 0 unavailable-to-available flips in scorable responses; 6 unscorable calendars whose flip counts are unknown.

### 6.2 Output-contract failures

The strict schema gate rejected 15 responses: 14 used literal printed codes such as NOC, A or X where the contract required NIGHT, AVAILABLE or UNAVAILABLE; one omitted February 1, 2032. These are output-contract failures, not evidence that every rejected cell was visually misread; the visual accuracy of rejected responses was not measured separately. The prespecified analysis assigns zero cell credit to each invalid calendar and does not normalize those codes after observing the outcomes. No repaired-output success rate is substituted for the frozen primary result.

Post hoc description of the 15 failures, from SCORES.json and OBSERVATIONS.json:

- The 14 status failures contained 75 non-contract status values: NOC 44, X 16 and A 15.
- Failures clustered by latent calendar. Four calendars (C04, C07, C09, C10) were invalid in all three renderings. C06 was invalid in two renderings and C05 in one.

### 6.3 Post hoc: accuracy among contract-passing responses

This analysis was not prespecified. It describes the 21 responses that passed the contract; it does not replace the zero-credit results in Table 2.

Table 4. Contract-passing responses by condition (post hoc).

| Condition | Contract-passing calendars | Statuses correct | Exact calendars |
|---|---:|---:|---:|
| typed | 7 | 203/205 (99.0%) | 4 |
| handwriting-font | 8 | 231/236 (97.9%) | 3 |
| degraded | 6 | 173/177 (97.7%) | 3 |
| all | 21 | 607/618 (98.2%) | 10 |

Among these 21 responses, all 105 non-empty day notes and all 21 global-note lists were reproduced exactly. All six day-note mismatches were notes added to dates whose gold note was empty: two repeated a note from another date in the same calendar (in one handwriting-font May calendar, 'swap OK' from May 29 was also assigned to May 31), three placed the status code A in the note field of an AVAILABLE date, and one added 'Tue mornings', text that does not appear in that calendar's gold notes. Ten of the 11 status mismatches occurred on blank (NOT_SPECIFIED) dates, which were returned as AVAILABLE four times, UNAVAILABLE three times and PM three times; the prompt states that a blank mark does not mean AVAILABLE. The eleventh was an AM date returned as NOT_SPECIFIED. None of the 83 unavailable days in these responses was returned as available.

Under the prespecified zero-credit rule, the credited status differences are driven largely by which responses passed the contract (7, 8 and 6 contract-passing calendars). Accuracy among contract-passing responses was similar across conditions, but visual accuracy of rejected responses was not measured separately; these results do not isolate visual reading from contract compliance.

### 6.4 Software verification

Software verification was separate from these model observations: 11 test methods passed; 36 PNGs decoded; all 67 frozen files reproduced identically in the same environment. Known-answer and missing-observation controls verified scorer behavior and were excluded from model results.

## 7. Limits and interpretation

This pilot substitutes a fully disclosed simulation for the newly authorized deliverable. It cannot validate human transcription, authored-versus-copyist intent, natural handwriting diversity, real phone capture, employee consent, scheduling safety or clinical use. Four fonts and twelve calendars are a small constructed sample. The prompt gives a clear legend, notes are short, marks come from six fixed categories and degraded images use one mild transformation recipe. One model and one local execution route cannot support cross-model generalization. There was no free-form or format-repair arm, so the effect of the output contract itself is not measured [3]. The post hoc analyses in sections 6.2 and 6.3 are descriptive and were chosen after the outcomes were seen. Errors are informative results; high accuracy would still require separate evidence before any real-world use.

## 8. Reproduction and provenance

Repository: https://github.com/Ledbetter117/ed-availability-intake-eval. This report belongs to edition simulation-1.1, release tag simulation-2026-11-21 (https://github.com/Ledbetter117/ed-availability-intake-eval/releases/tag/simulation-2026-11-21). Its study inputs, model observations, scorer and scores are byte-identical to release simulation-2026-11-03 (https://github.com/Ledbetter117/ed-availability-intake-eval/releases/tag/simulation-2026-11-03, commit 4e3ed4744a7a36bb9112895936ed0b02fdb4ce77).

The frozen package contains the prospective plan, generator, strict scorer, focused tests, all font licenses, twelve gold calendars, thirty-six images and randomized image-only request input. The base software commit of the study is e7d4f28c00b258ff0d9c421e9e696a11840652f8. This separate edition does not change original human-study versions. Actual responses are saved separately from frozen source inputs and test controls. Commands for tests, replay and rendering are in simulation/README.md.

The native request records specify temperature 0, a maximum of 4,096 output tokens and a 600-second timeout per request. The endpoint did not independently echo every sampler setting or an engine-build identifier; EXECUTION-SETTINGS.json preserves the available per-request metadata. Public assistant text is unchanged; private paths were removed only from metadata. Rescoring the public projection produced exactly the same complete score object as scoring the original collection. No observation was replaced or retried in the primary dataset.

Printed numbers are bound to saved fields by a checker: `python -B tools/report_binding_check.py paper/REPORT-NUMBER-BINDINGS.json`. It recomputes each bound quantity from the saved results and compares it with the printed table cell or sentence in both the Markdown source of this report and its PDF. Its coverage is listed claim by claim in paper/REPORT-NUMBER-BINDINGS.json: every cell of Tables 1–4 except the descriptive "Not recorded" row, and the listed numerical statements in the abstract and sections 3 to 6. Other retained numbers, such as the software-verification counts in section 6.4, are mapped descriptively in simulation/NUMERICAL-SOURCES.json and are not bound by the checker.

## 9. Review arrangement and AI disclosure

The simulation-1.0 edition was built and reviewed by OpenAI Codex model contexts: a lead context performed the integrated review, and separate producer contexts built the edition. They share one model family, so their checks are not independent. This was not human, clinical or external peer review. The study observations came from the local model in Table 1; no Anthropic Claude inference produced study observations.

This simulation-1.1 revision was drafted by Anthropic Claude. An OpenAI GPT/Codex reviewer reviewed the first revision candidate and found its core numbers and post hoc tables correct; the corrections it requested are incorporated. The reviewers are model contexts, not human or clinical reviewers, and a cross-family label does not establish statistical independence. Galen Coulter-Ledbetter set the concept and scope and authorizes publication.

AI assistance was used to implement and review the software and to draft this report. Actual model observations are identified separately; no synthetic test control is represented as an observed model response.

## References

1. Liu Y, Li Z, Huang M, Yang B, Yu W, Li C, Yin X, Liu C-L, Jin L, Bai X. OCRBench: on the hidden mystery of OCR in large multimodal models. arXiv:2305.07895v7, 2024. https://arxiv.org/abs/2305.07895. Journal DOI listed on arXiv: 10.1007/s11432-024-4235-6. Abstract read 21 November 2026.
2. Marti U-V, Bunke H. The IAM-database: an English sentence database for offline handwriting recognition. International Journal on Document Analysis and Recognition. 2002;5:39–46. https://doi.org/10.1007/s100320200071. Publisher abstract read 21 November 2026.
3. Tam ZR, Wu C-K, Tsai Y-L, Lin C-Y, Lee H-y, Chen Y-N. Let Me Speak Freely? A Study On The Impact Of Format Restrictions On Large Language Model Performance. In: Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing: Industry Track. Miami, Florida, US: Association for Computational Linguistics; 2024:1218–1236. https://doi.org/10.18653/v1/2024.emnlp-industry.91. ACL Anthology record and abstract read 21 November 2026; full text not read.
4. Brown LD, Cai TT, DasGupta A. Interval estimation for a binomial proportion. Statistical Science. 2001;16(2). https://doi.org/10.1214/ss/1009213286. Crossref record and the abstract in the University of Pennsylvania repository record read 21 November 2026; page numbers are omitted because the Crossref record lists none and secondary listings disagree.
5. Field CA, Welsh AH. Bootstrapping clustered data. Journal of the Royal Statistical Society: Series B. 2007;69(3):369–390. https://doi.org/10.1111/j.1467-9868.2007.00593.x. Publisher abstract read 21 November 2026.
