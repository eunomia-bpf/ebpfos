# Outcome columns were omitted from table counts

The data reader selected table counters using column-name patterns that covered
`status` and `verdict`, but omitted `admit` and `stage`. A named header therefore
did not guarantee that its admission and failure-stage columns reached the key
extract.

## Observed gap and repair

The retained `results/m2-address-layout-round-20261007.tar.gz` contains a
1,012-row `per-function.tsv` with `closure_compiled_admitted` and
`historical_stage`. The first extract retained its row count and idiom counts,
but omitted those two outcome distributions. Reading that table in full
recovers 12 `confirmed` and 1,000 `unmeasured` rows. The historical stages total
1,012: load 805, entry 65, blank 23, extract 11, codegen 99, lower 2,
unmeasured 4 and workload 3.

The [run analysis](../history/data/m2-address-layout-round-20261007.tar.gz.md)
and [corrected CSV](../history/data/m2-address-layout-round-20261007.tar.gz.key.csv)
retain these fields with the raw member name. These are historical cohort
categories, not the configured-image closure headline or current WK admission.
No compiler, verifier or guest was rerun.

## Cause and trade-off

A narrow selector keeps raw instruction traces out of small key-data CSVs,
but can also discard semantically important named outcome columns. Keeping all
table cells would restore detail at substantial storage cost. The reader now
includes admission, stage, mismatch and difference columns in its existing
categorical counters; original raw stays retained for unresolved schemas or
incomplete extraction. Aggregated distributions still do not preserve each
function's verdict.

## Implementation and early detection

The selection lives in [results-records.py](../../scripts/results-records.py).
Compare named outcome columns against the extracted counters, and check that
each outcome distribution totals the table's recorded row count. Publication
and raw retention remain governed by [AGENTS.md](../../AGENTS.md#execution-evidence).
