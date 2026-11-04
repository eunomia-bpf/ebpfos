# Outcome columns were omitted from table counts

The data reader selected table counters using column-name patterns that covered
`status` and `verdict`, but omitted `admit` and `stage`. A named header therefore
did not guarantee that its admission and failure-stage columns reached the key
extract.

## What happened

On 2026-10-10 [4e81a6f5](https://github.com/eunomia-bpf/ebpfos/commit/4e81a6f5) restored outcome distributions in nine retained M2 table extracts. This lane did not repeat the archive extraction.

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

On 2026-10-10 [9c7b9673](https://github.com/eunomia-bpf/ebpfos/commit/9c7b9673) corrects a further instance in retained `results/i-array-unified-20261005.tar.gz`: its 1,062-row outcome tables use `first_failure_stage`/`first_failure`, and build tables use `stage`/`reason`. Selecting only exact `status`/`verdict` names preserved aggregate categories but omitted the function/outcome pairs. The existing reader now selects those named columns together with function names, retaining identities as well as counts. Earlier retained records are selected for rereading; this correction establishes no new admission result. [The headerless lesson](headerless-result-tables.md) separately records that archive's source-defined native-address inventory format.

## Root cause

The categorical selector recognized some naming conventions but omitted admission and failure-stage columns. A syntactically usable header was mistaken for adequate outcome coverage. The missing distributions were present in the actual table and recoverable from retained raw.

## Options and trade-offs

A narrow selector keeps raw instruction traces out of small key-data CSVs,
but can also discard semantically important named outcome columns. Keeping all
table cells would restore detail at substantial storage cost. The reader now
includes admission, stage, mismatch and difference columns in its existing
categorical counters; original raw stays retained for unresolved schemas or
incomplete extraction. Aggregated distributions still do not preserve each
function's verdict.

The selector change is host reporting work, with no altered Linux behavior, stock-verifier verdict or runtime performance. It fits [Design P9/Measurement](../../docs/design.md) by preserving measured categories while limiting committed data size. Retained unknown schemas and saved-cell-only recovery still need their explicit limits; extending column patterns cannot recover an already discarded per-function observation.

## Decision and rule location

The selection lives in [results-records.py](../../scripts/results-records.py).
Compare named outcome columns against the extracted counters, and check that
each outcome distribution totals the table's recorded row count. Publication
and raw retention remain governed by [AGENTS.md](../../AGENTS.md#execution-evidence).

## Notice it early

Audit every semantic outcome column against the extracted distributions, including admission and failure stage, before raw cleanup. Sum each distribution to the source row count and retain blank categories. Keep historical cohort counts separate from the current whole-image denominator and named-body verdicts.

## Related lessons

[Headerless tables](headerless-result-tables.md), [register traces versus key data](verifier-register-traces-versus-key-data.md), [reader restart publication](reader-restart-unpublished-records.md), [historical measurement identity](measurement-identity-drift.md).

On 2026-10-10 [076a627f](https://github.com/eunomia-bpf/ebpfos/commit/076a627f), three retained October 7 `v-private-global-*` bug controls also exposed omitted log fields: their `PRIVATE_GLOBAL_FACTS changes=` counters and `private_global_fact function slot=… cells=…` records were not selected. Raw rereads recover all lines in [the escape analysis](../history/data/v-private-global-self-escape-20261007.tar.gz.md), [bound analysis](../history/data/v-private-global-write-bound-control-20261007.tar.gz.md) and [width analysis](../history/data/v-private-global-write-width-control-20261007.tar.gz.md), each with its adjacent CSV. Changes=4 or 11 count pre-fix compiler transformations, including erroneous recoveries; they do not count newly admitted functions or prove that the control executed. A selector must preserve a recorded diagnostic without assigning it an admission meaning. [76e85540](https://github.com/eunomia-bpf/ebpfos/commit/76e85540) also recognizes `first_failure` in large JSON outcome lists; this is a reader decision, not validation of those historical outcomes.

The retained [wait-caller analysis](../history/data/m2-wait-callers-20261007.tar.gz.md) exposed a log-summary omission too: the selector omitted unittest's `Ran … tests in …s` and `OK` totals, while the extract cap also left the earlier `FAILED` total out of the CSV. Rereading preserves the earlier 13-test suite's one failure and the later 19-test suite's passing summary with original line coordinates, without collapsing the failure into the later result. The [311-test host record](../history/data/u-kfifo-final-host-tests-20261007.tar.gz.md) needed the same summary recovery. These host verdicts establish no KVM execution or stock admission; the wait-caller extract's separate cap limitation remains.

The reader now selects unittest's exact `Ran … tests in …s` and `OK` summary lines as well as its existing failure diagnostics. A check against the retained 13-, 19- and 311-test logs confirms those lines are kept; an instruction trace containing `OK` still stays excluded. This repairs future host-log extracts without assigning a stock-verifier meaning to a host test result.

The retained AVX probe's [capped late-member omission](extract-cap-hides-later-members.md), [e4555247](https://github.com/eunomia-bpf/ebpfos/commit/e4555247), now has a separate lesson. The reread preserves earlier failures and source-summary scope; no missing SSE guest log is supplied, and empty codegen logs establish no success.

The later [host-summary lesson](host-test-summary-extraction.md) owns [d46a365f](https://github.com/eunomia-bpf/ebpfos/commit/d46a365f)'s generic exact-line repair and the retained failed/passing suite controls. Selecting a host result line and assigning its evidentiary meaning remain different decisions.


The [optimized-save history record](../history/data/px3-xsaveopt-save-history-20261010-01.md) retains another host report failure after successful guest execution: the first group audit selects `reference_changed`, while the actual extracted column is `ref_changed`. Its failed-audit CSV preserves the KeyError. Selecting the real source-defined column lets the audit finish; every scalar and byte-change map matches compressed guest records. No save operation or guest rerun was repaired, and the failed host report is not a failed native instruction.


October19 [byte-swap boundary family/CSVs](../../experiments/p-asm-files/byte-swap-20261019/analysis.md):the frozen reader assumes every four-column CSV row is a Boolean assertion andmisreads the family result. Explicit shared byte-output mode compares complete native/replacement logs andphase exits;all6 match andthe negative mismatch/failed-exit control passes. Preserve the initial report assertion;no KVM orcompiler rerun follows this extraction-only correction.
