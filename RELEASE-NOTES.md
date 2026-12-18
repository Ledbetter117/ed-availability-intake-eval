# Simulation report edition simulation-1.1 - 21 November 2026 (package finalized 8 December 2026)

Release tag for this edition: `simulation-2026-11-21`. *Date provenance:* the manuscript and frozen PDF were finalized on 21 November 2026; repository metadata, workflow hardening, and release checks were completed on 8 December 2026 under the paper's pre-bound tag `simulation-2026-11-21` so printed PDF links resolve intact. This edition revises the simulation report and its supporting files. It adds no model inference. The frozen inputs, model observations, scorer, scores and figure are byte-identical to release `simulation-2026-11-03`.

## Changed

- Report (`paper/SIMULATION-PILOT.md` and its PDF; `docs/SIMULATION-STUDY.md` is an identical copy): new title and abstract; purpose, audience, research questions and contribution; focused related work with each source's reading limit; handwriting-font terminology; a model and runtime identification table; post hoc descriptions of the 15 output-contract failures and of accuracy among the 21 contract-passing responses, labelled post hoc; an interpretation that states the design does not separate visual reading from contract compliance in rejected responses; repository and edition links; review arrangement and AI disclosure.
- Number binding: `paper/REPORT-NUMBER-BINDINGS.json`, `simulation/report_number_sources.py` and `tools/report_binding_check.py` bind 65 printed claims to saved source fields and check them in both the Markdown and the PDF. `tools/test_report_binding_check.py` runs 12 binding tests (1 clean-report pass check + 11 deliberate-failure controls). `simulation/NUMERICAL-SOURCES.json` points to the binding file for the post hoc quantities.
- README & docs (`2026-12-08` finalization refinements): removed `"daily multi-EHR and clinical-AI user"`, added `"Built with AI-assisted coding"` and paired-repo cross-link to `ed-roster-gap-lab`, surfaced the paired simulation table and figure directly in `Current simulation edition`, updated `Repo layout` / `Roadmap` / copy-paste verification commands (including `-r simulation/requirements-report.txt`), fixed the 5-vs-6 schema wording and `python` / `--allow-unverified` order, updated `SECURITY.md` PDF/simulation-data boundaries, and added historical update notes in `docs/CORRECTIONS.md`.
- Release hygiene: CI dependency audits cover `requirements.txt`, `requirements-guard.txt`, `requirements-audit.txt`, `simulation/requirements-report.txt`, and `requirements-release-env.lock.txt`; `public-release-guard.yml` uses `--only-binary=:all: -c requirements-release-env.lock.txt`; a new CI job runs the report-number check and its controls; Git ignores `run.lock` files. Note: `.public-release-exceptions.json` and `tools/gitleaks.toml` exceptions expire `2027-02-01`.
- Release checks for this edition are in `simulation/evidence/RELEASE-CHECKS-simulation-1.1.json`. `simulation/evidence/RELEASE-CHECKS.json` still describes the simulation-1.0 report and PDF and is kept unchanged.
- `portfolio/LINKEDIN-SIMULATION-DRAFT.md` was revised and remains an unpublished draft.

## Post-freeze forensic notes (8 December 2026 raw-log audit; PDF bytes unchanged)

- **Load metadata coverage:** `simulation/results/EXECUTION-SETTINGS.json` recorded non-null `effective_load` / `drafter` fields on `2 of 36` requests (indices `0` and `20`, including `reasoning_budget: -1`); the remaining `34/36` requests logged `null` for those metadata keys.
- **Diagnostic mapping of the 15 rejected observations:** Under a post hoc diagnostic mapping of printed legend codes (`A->AVAILABLE`, `NOC->NIGHT`, `X->UNAVAILABLE`) on `simulation/results/OBSERVATIONS.json`, `12/14` literal-code failures matched gold exactly, `2/14` (`C06 typed`, `C07 handwriting-font`) also contained extraction errors (including one shifted non-empty day note `"after 10"`), `0/82` unavailable cells in rejected responses flipped, and primary scoring remains strictly uncredited (`4/12`, `3/12`, `3/12`).

## Unchanged

Frozen study inputs, model observations, scores, the figure, prespecified results, historical reports and all earlier tags.

## Limits

No human handwriting, clinical, staffing-safety or peer-review result is claimed. The study edition was built and reviewed by OpenAI Codex model contexts of one family. Anthropic Claude drafted this revision, and an OpenAI GPT/Codex reviewer reviewed its first candidate. These are model reviews, not human or clinical review.

---

# Simulation edition simulation-1.0 - 3 November 2026

Release tag: `simulation-2026-11-03` (release commit `4e3ed4744a7a36bb9112895936ed0b02fdb4ce77`). Published the frozen paired simulation study (12 fictional calendars × 3 matched renderings = 36 local-model observations, strict scorer, `simulation/FREEZE.json`, `simulation/results/OBSERVATIONS.json`, `SCORES.json`, and the initial 4-page `paper/SIMULATION-PILOT.pdf` / `docs/SIMULATION-STUDY.md` report). Strict exact-calendar recovery was 4/12 typed, 3/12 handwriting-font, and 3/12 degraded; 15/36 failed the strict output contract. Study inputs, observations, and scores remain byte-identical in `simulation-1.1`.

---

# Software release - 3 November 2026

This release publishes the corrected synthetic evaluation, repaired execution tools, and a technical report. It adds no new model inference or real-photograph result. The original two photograph-probe endpoints remain open. Historical releases and preregistration records are preserved.

## Delivered and checked

- Corrected note-error definitions and prediction denominators, document-level results, and a numerical source map. Root independently recomputed 36 source/count checks.
- Repaired local authentication, credential-reflection handling, request accounting, resumption and installation integrity.
- Original two-arm photo-probe software, local-only route, baseline identity/completeness checks, and preserved amended scope.
- Full software verification: 246 PASS, zero FAIL, nine UNVERIFIED in the temporary package environment. Private stored-answer re-scoring: 120 PASS, zero FAIL, four UNVERIFIED. These overlap; they are not added together as unique coverage.
- A separate same-family reviewer passed 16 repair regressions and seven grouped additional checks. The root separately reproduced credential protection and checked the paper's numbers.
- Readable PDF and Markdown technical report, reproducible tests, source map, portfolio summary and prepared LinkedIn announcement.

## Limits

Private raw answers are intentionally excluded from this repository. Git-aware tests require a real checkout; pixel-identical rendering requires the original font/library environment. Two partial Content-Length HTTP-body observations remain unverified on the tested Windows host; deterministic stream and chunked-body controls pass. See `docs/VALIDATION.md`.

No local model accuracy, real handwriting accuracy, clinical benefit, safe staffing, peer review or human-study completion is claimed. Generated labels cannot replace genuine author intent. The release uses the distinct `software-2026-11-03` tag and does not declare the original empirical v1.1 endpoint complete.

Git preserves exact reviewed bytes using `.gitattributes`. The forty reference JSON files and dataset PNGs are unchanged in the staged Git content; copy-time line-ending differences do not represent label edits. The original history remains available.
