# Consumer Contract Evolution Gate

**AI-assisted independent synthetic technical demonstration.** A data governance and release-review workbench that checks whether a producer's invoice-event contract is compatible with distinct ledger, audit and analytics consumers. No real client data, production inference or release certification.

## Why build this?

An invoice amount expressed in minor currency units can silently become major units without changing its integer type. A producer can also widen a settlement enum or permit nulls that violate a particular consumer's assumptions. Compatibility is directional: new producer values must remain within what the consumer accepts, and extra producer keys need not break a projecting reader. Nullable means a key can hold null, not that its presence is optional.

## Run locally
Python 3.12. Install dependencies once; the application uses synthetic data, no API keys, no remote service calls.
```sh
python -m venv .venv
# activate .venv for your OS
python -m pip install -r requirements.txt
python -m unittest -v
uvicorn app:app --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000. Choose one producer mutation, sample size and simulation seed. Inspect the three-consumer matrix, candidate schema, specific evidence and downloadable full findings.

```sh
curl 'http://127.0.0.1:8000/api/report?seed=59&scenario=runtime_bad_type&sample_size=20'
curl 'http://127.0.0.1:8000/api/evidence.csv?scenario=unit_change'
```

## Design
- `compatibility.py` defines immutable-by-convention baseline schema, explicitly projected consumer requirements, deterministic mutation generator, declaration and row validation, and the paired benchmark. It deep-copies the producer schema so tests cannot mutate the baseline.
- `app.py`: validated report API and evidence CSV. Sample size cannot exceed the generated cohort.
- `index.html`, `ui.js`, `style.css`: dependency-free responsive reviewer interface; compare gate outcomes and drill down to consumer field and record findings.
- `benchmark.json`: frozen seeded experiment; tests recompute all counts.

Four cumulative gates: required key and declared type; add nullability, unit, meaning, consumer-domain subset; add observed row checks on first N records; add full generated scan. Integer validation rejects booleans. The sample is a prefix, not a probability sample; the full scan is a diagnostic comparator. Injected impacts are a declared scenario matrix independent of gate outputs.

## Measured synthetic benchmark

30 seeds × 10 producer scenarios × 3 consumers = 900 consumer-release comparisons (180 synthetic events each, first 20 sampled). 390 intentionally affected consumer comparisons, 510 clean by construction. The 10 mutations span compatible additive/narrowed schema and incompatible removals, units, enum expansion, nullable fields, undeclared row anomalies and hidden semantic drift.

| Gate | Holds among 390 injected impacts | Missed impacts | False holds among 510 |
|---|---:|---:|---:|
| Required name + type | 90 (23.08%) | 300 | 0 |
| Declared contract | 240 (61.54%) | 150 | 0 |
| Contract + first 20 rows | 255 (65.38%) | 135 | 0 |
| Contract + full scan | 330 (84.62%) | 60 | 0 |

All 60 remaining hidden-meaning impacts deliberately retain nominal metadata and compliant scalar values while changing gross to discounted amounts. A gate cannot establish source truth from self-declared metadata alone. The row-violation scenarios put one fault at a random seeded position; prefix sampling found 15 of 90 affected comparisons, full scan found all 90. These are constructed examples, not empirical accuracy or a claim that the full gate is production-safe.

```sh
python -c 'import json; from compatibility import benchmark; print(json.dumps(benchmark(),indent=2))'
```

## Limits
The producer declaration and consumer requirements are predetermined in this demo. Actual compatibility must consider decimal precision, schema registry/versioning, serialization, default/optional presence, nested schemas, keys and referential constraints, invariants, ranges, real producer semantic attestations and representative replay. No schema migration is performed and no automatic release approval is returned. No arbitrary user input data, persistent store, identity management or production scalability. The full-scan evidence response is intentionally bounded to synthetic cohorts. Static routes, JS syntax, exact policy test cases, benchmark and API/CSV integration verified; interactive browser QA unverified. Public technical demonstration for inspection; no reuse/license grant is implied. Dependencies retain their licenses.
