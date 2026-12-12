# Consistency guards for pagination metamorphic testing

This is a **controlled conceptual replication and benchmark study**, not evidence from production APIs. One local SQLite-backed REST service supports offset and keyset pagination. Five verdict/environment treatments are compared with a separate list-based specification and controller event log. See `protocol/main_protocol.md` for the exact design and `protocol/deviations.md` for the substantive post-freeze scoring correction and the plotting correction.

## Quick start

Python 3.12 is recommended. The benchmark and its validation use only the Python standard library (including SQLite). No database server, credentials, paid API, or internet connection is needed during experiments.

```powershell
python -m unittest discover -s tests -p test_validation.py -v
python src/experiment.py --phase pilot --out data/my_pilot
python src/experiment.py --phase main --out data/my_replication
```

Use a new output directory: existing data are never overwritten. The main command verifies frozen source hashes. Do not edit frozen files to bypass this check. For an extended study, make and document a new protocol and a separate run script. Each complete main run executes 15,600 treatment runs; on the recorded laptop this is a substantial local task, not an instant demo. A pilot contains 780 runs on an excluded seed. The runner binds only to 127.0.0.1 on an ephemeral port and closes its own server when finished.

To regenerate tables and figures from the delivered data:

```powershell
python -m pip install -r requirements-analysis.txt
python analysis/adjudicate.py data/main/runs.jsonl analysis/adjudicated/runs.jsonl
python analysis/analyze_results.py --input analysis/adjudicated/runs.jsonl --out analysis/results
python analysis/audit_data.py data/main 15600
python -m unittest discover -s tests -p test_reporting.py -v
```

`analysis/analyze.py` is the verbatim frozen script; its Fig2 lookup bug is preserved for provenance. Use the corrected `analysis/analyze_results.py`. Tabular estimands and uncertainty calculations are unchanged. `analysis/audit_data.py` is an additional post-run audit, not the checker being evaluated.

The frozen runner records provisional detection scores. **Use analysis/adjudicate.py before interpreting detection or precision.** The conservative final score requires an applicable comparison as well as a page-level specification fault; an unrelated fault during an invalid live-data comparison does not earn credit. Original provisional results are retained as sensitivity analysis in analysis/provisional_results. This post-freeze metric correction is explained in protocol/deviations.md and the manuscript; checker behavior and all traces are unchanged.

## Files

- `src/benchmark.py`: SQL subject, HTTP wrapper and deterministic mutation controller. Seeded mutation branches are plainly named; run one fault at a time.
- `src/checker.py`: black-box checker. It receives only URL, public mode contract, method and cap. It has no controller/specification imports or access to fault labels in requests.
- `src/specification.py`: pure Python page specification; evaluator only.
- `src/experiment.py`: reset, randomized treatment order, controller adjudication and logging.
- `tests/test_validation.py`: edge cases, real fault counterexamples, legitimate drift, snapshot violations, ABA, budget exhaustion, HTTP errors and fake transport/cycle faults.
- `data/main/runs.jsonl`: one row per treatment run. `traces.jsonl.gz`: all JSON requests/responses, expected states, event histories, attempts and specification counterexamples. `environment.json`: versions and timing.
- `data/pilot` and `data/pilot_keepalive`: excluded pilot evidence.
- `analysis/results`: machine-generated summaries, per-configuration tables, per-fault tables, paired bootstrap effects, reasons, family coverage and figures.
- `analysis/audit`: complete-data audit report and illustrative raw traces.
- `literature/comparison.md`, `search_log.md`, `bibliography.json` and `references.bib`: targeted review and verified bibliography. Original scholarly PDFs retained privately in the working folder are excluded from the distributable package.

## Public API contract

`GET /records?size=5` supports sizes 1,2,5,11 and optional JSON `cursor`. Follow `next` until null; an error is never exhaustion. Ordering is ascending `(score,id)` with a unique ID tie-breaker. Offset cursors are zero-based indexes; keyset cursors are the last returned `[score,id]` and use strict tuple inequality. All matching records must be included in a static/shared-view traversal.

Live mode guarantees only each page against the collection at that request; it does not guarantee a duplicate-free overall traversal when records move or offsets shift. Versioned mode exposes an atomic page version and `GET /version`, a monotonic collection counter that advances on every commit. Unknown mode exposes no consistency evidence. `POST /snapshots` creates a view and returns its token/version; pass that token on both traversals. It promises the same immutable view across requests. Snapshot creation is a SQL table copy, not an MVCC or distributed implementation. The same service supplies all modes; none is an independent system.

## Interpretation and costs

Detection denominator includes every run on a previously verified faulty variant, even if a method abstains or the chosen environment does not trigger that defect. `observed_fault` separately records whether its actual trace violated the specification. A common omission may pass both traversals; an invariant is not a complete oracle. The frozen treatment changes the environment and can prevent snapshot faults from manifesting.

Request caps include guard, retry and snapshot calls. Reset uses a local schema creation/bulk insert and is timed separately; it is not an HTTP test request. Timing includes the loopback client, JSON, server, SQL and controller logging during requests, but excludes the later evaluator and gzip export. There is no estimate of production snapshot storage, downtime, human debugging effort or network latency. No human review or acceptance is claimed.

## Reuse and publication

New benchmark code is provided under MIT (`LICENSE`). Synthetic records contain no human data. Python is PSF licensed; SQLite is public domain. Installed analysis libraries have their own licenses and are not vendored in the release ZIP. Do not redistribute the attached proposal or third-party full papers as if authored by this project. This archive is a locally prepared supplement, not evidence of publication or journal acceptance.

## Supplement contents

This code/data supplement includes all recorded main and pilot evidence, both scoring definitions, reproducible analysis, literature records and validation logs. It excludes manuscript submission correspondence, residential contact information, publication advice, third-party full papers and installed dependencies. The manuscript is supplied separately. `artifact_manifest.json` records SHA-256 hashes for all included files.
