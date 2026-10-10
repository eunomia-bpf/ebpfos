# Byte-result assembly flags: historical evidence

Raw: `results/p-byte-flags-20261009.tar.gz`. Original CSV pages: [p-byte-flags-20261009.tar.gz.001.csv](p-byte-flags-20261009.tar.gz.001.csv), [p-byte-flags-20261009.tar.gz.002.csv](p-byte-flags-20261009.tar.gz.002.csv), [p-byte-flags-20261009.tar.gz.003.csv](p-byte-flags-20261009.tar.gz.003.csv).
[Named table extract](p-byte-flags-20261009.tar.gz.schema.csv) preserves every original schema line,
source-defined fields and the previous analysis's technical observations.
[Lane round history](../2026-10-10-p-planner-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Byte-result assembly flags | Not measured; no rule admission credit | Saved 39 host tests pass; no guest differential execution is recorded here. |

The old compiler retains flag sites. Saved assembly inventory falls from 5,258 to 5,248 nonempty functions with 38 extra lowered sites, but WK admission gain is not claimed. The file batch compiles 27 selected bodies; its stock admission remains pending. Linked scalar C register ABI requirements, exception-recovery failures and remaining callbr constraints are preserved. These compiler/body counts are not newly admitted functions.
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
