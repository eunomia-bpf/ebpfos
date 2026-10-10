# Varargs archive audit: saved metadata

Raw: `results/sc-varargs-effects-20261009-archive-audit.json`. Key data: [sc-varargs-effects-20261009-archive-audit.json.001.csv](sc-varargs-effects-20261009-archive-audit.json.001.csv).
The original observations, saved summary/check fields and
previous analysis's technical details remain in CSV. This review ran no
compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved outcome |
| --- | --- | --- |
| Archive inventory and saved owned-source comparison | None; metadata only | No guest execution or differential test. |

## Current result and open problems

The CSV preserves the complete saved archive audit object, including archive identity, source paths and recorded comparisons. This is an archive/build bookkeeping record; artifact classifications and success fields are not execution evidence. The [compiler record](sc-varargs-effects-20261009.tar.gz.md) owns the substantive result.

The extracts preserve selected observations and source coordinates; identical
repetitions retain occurrence/first-last information without their full order.
Artifact/ELF classifications remain build diagnostics. No saved success token
extends the workload oracle or establishes concurrent behavior or BusyBox.

## Retention

The raw was removed after its earlier analysis and companion CSVs were
pushed, as recorded in [INDEX](INDEX.md). Historical raw paths identify the
original run; this condensation uses the published extract and claims no rerun.
