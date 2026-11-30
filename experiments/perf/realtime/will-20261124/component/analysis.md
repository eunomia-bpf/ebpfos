# Scoped publication component records

## Question

Can one source component retain publication decisions and callback-owned bytes through the scoped workload lifecycle? This directory contains the component definitions, producer inputs and the retained diagnostic ledger.

## Setup

The site configurations pin kernel `c6426300d83284b1a41d6fc039ca20944912e017`. The current [repair-units.json](repair-units.json) describes 4 translation units and 6 explicit roots. Earlier jobs retain their own publication-root counts; the current input is not substituted for their historical configuration.

[prepare.py](prepare.py) delegates to the existing source producer and package/link path. [site-config.json](site-config.json), [retirement-site-config.json](retirement-site-config.json) and [visitor-site-config.json](visitor-site-config.json) retain the corresponding site requests. The parent [analysis](../analysis.md) holds the workload context.

## Results

[decision-retain-results.csv](decision-retain-results.csv) contains 71 rows for 71 distinct jobs. Every row retains its phase, job/trial, return code, elapsed time, publication roots, guest completion and new scoped metric count.

| Field | Recorded value | Rows |
|---|---:|---:|
| `returncode` | 0 | 38 |
| `returncode` | 1 | 33 |
| `publication_roots` | 0 | 52 |
| `publication_roots` | 1 | 1 |
| `publication_roots` | 5 | 3 |
| `publication_roots` | 6 | 2 |
| `publication_roots` | 7 | 2 |
| `publication_roots` | 8 | 2 |
| `publication_roots` | 9 | 4 |
| `publication_roots` | 10 | 5 |
| `guest_completion` | 0 | 64 |
| `guest_completion` | 1 | 5 |
| `guest_completion` | 6 | 1 |
| `guest_completion` | 30 | 1 |
| `new_scoped_metrics` | 0 | 69 |
| `new_scoped_metrics` | 6 | 1 |
| `new_scoped_metrics` | 30 | 1 |

The two rows with nonzero `new_scoped_metrics` remain individually visible:

| Job | Return code | Publication roots | Guest completion | New scoped metrics |
|---|---:|---:|---:|---:|
| 2492 | 1 | 10 | 6 | 6 |
| 2508 | 1 | 10 | 30 | 30 |

Raw queue records are addressed by `/workspaces/store/queue/job-<job>/trials/<trial>/`; the exact identifiers are in the CSV. Their receipts and worker output retain the individual attempts. Guest exports and workload summaries are linked by those attempts and the parent report.

## Scope and conclusion

The ledger includes producer runs, guest attempts and host analysis. A return code of zero does not establish guest completion. Nonzero job return codes coexist with the recorded metric counts above. Publication-root and completion counts describe their individual rows; they are not summed into a new cohort or interpreted as distinct successful versions.

These records document the component preparation and observed lifecycle outcomes across all 71 attempts. Timing comparisons and workload acceptance remain with their recorded cohorts. This report adds no build, guest replay or performance measurement.
