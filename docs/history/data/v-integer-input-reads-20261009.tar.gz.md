# Source integer-input reads: historical evidence

Raw: `results/v-integer-input-reads-20261009.tar.gz`. Original CSV pages: [v-integer-input-reads-20261009.tar.gz.001.csv](v-integer-input-reads-20261009.tar.gz.001.csv), [v-integer-input-reads-20261009.tar.gz.002.csv](v-integer-input-reads-20261009.tar.gz.002.csv), [v-integer-input-reads-20261009.tar.gz.003.csv](v-integer-input-reads-20261009.tar.gz.003.csv), [v-integer-input-reads-20261009.tar.gz.004.csv](v-integer-input-reads-20261009.tar.gz.004.csv).
[Named table extract](v-integer-input-reads-20261009.tar.gz.schema.csv) preserves every original schema line,
source-defined fields and the previous analysis's technical observations.
[Lane round history](../2026-10-10-v-verifier-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Source integer-input reads | Not measured; no rule admission credit | Saved native/eBPF comparison: 4,096 cases each, zero six-word differences. |

Baseline native execution completes, but the BPF baseline rejects R1 scalar-memory access. Transported pointer words and annotated inputs retain source-type exclusions. Literal-address `apic_mem_wait_icr_idle` and output-buffer rejection `ip6_compressed_string` are unchanged. Earlier pre-source-guard comparisons remain recorded; final source regressions claim no stock admission. Core execution and WK admission delta are unmeasured.
Commands, source/plugin/compiler identities, verifier logs and failed attempts
remain in the original CSV pages. These are historical observations for the
recorded inputs, not a new whole-image result or BusyBox execution. Host
compiler counts and artifact classifications remain diagnostics. Repeated
selected log lines retain occurrence counts and first/last coordinates, not
the ordering of repetitions; no missing execution is inferred.

## Table schema recovery

Both saved tables match the historical source bytes: `e3a8a9736` ownership
rules distinguish owner/pointer/count declarations from `zero owner field`;
`1f8543dc9` expected-ID fixture pairs operation with decimal fixture-image
BTF-function ID. [Consuming source evidence](v-global-address-words-20261009.tar.gz.schema.csv)
defines these fields. Fixture IDs belong to the historical fixture image;
they are not discovery results for the run's guest or today's image. The
removed migration route is not restored.

## Retention

Both table-schema holds are resolved. Raw remains until this analysis and
every linked CSV page are pushed, and the archive is older than a day.
Earlier positional observations are kept; the supplemental extract records
their meaning without rerunning the input.
