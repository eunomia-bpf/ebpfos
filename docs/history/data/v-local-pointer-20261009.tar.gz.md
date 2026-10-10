# Source local-pointer reads: historical evidence

Raw: `results/v-local-pointer-20261009.tar.gz`. Original CSV pages: [v-local-pointer-20261009.tar.gz.001.csv](v-local-pointer-20261009.tar.gz.001.csv), [v-local-pointer-20261009.tar.gz.002.csv](v-local-pointer-20261009.tar.gz.002.csv), [v-local-pointer-20261009.tar.gz.003.csv](v-local-pointer-20261009.tar.gz.003.csv).
[Named table extract](v-local-pointer-20261009.tar.gz.schema.csv) preserves every original schema line,
source-defined fields and the previous analysis's technical observations.
[Lane round history](../2026-10-10-v-verifier-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Source local-pointer reads | Not measured; no rule admission credit | Separate saved native/eBPF KVM boots for `promoted_pointer`: 4,096 pairs, zero differences. |

The execution control uses two constant stack pointer-array element loads. Dynamic stack pointer-array selection still rejects with scalar provenance; that failure is not fixed by the constant-load comparison. Baseline stack-argument failure, corrected core compiler comparison and source regressions remain recorded. Core execution and WK admission delta remain unmeasured.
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
