# Atomic-region trial: historical evidence

Raw: `results/p-atomic-regions-20261009.tar.gz`. Original CSV pages: [p-atomic-regions-20261009.tar.gz.001.csv](p-atomic-regions-20261009.tar.gz.001.csv), [p-atomic-regions-20261009.tar.gz.002.csv](p-atomic-regions-20261009.tar.gz.002.csv).
[Named table extract](p-atomic-regions-20261009.tar.gz.schema.csv) preserves every original schema line,
source-defined fields and the previous analysis's technical observations.
[Lane round history](../2026-10-10-p-planner-rounds.md) retains the sequence.
This review ran no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Atomic-region trial | Not measured; no rule admission credit | Not run; the saved trial has no image-wide effect. |

The source rule was not retained. The comparison records identical inventory, zero newly lowered sites and zero functions leaving nonempty assembly; 39 host controls are recorded. Baseline is the frozen `p-mc-configured-20261009T055520Z` assembly plugin, with its prepared-source path retained. Unsupported baseline byte-encoded SHA assembly, constraints and first function remain in the extract. Host diagnostics establish no guest execution or admission gain.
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
