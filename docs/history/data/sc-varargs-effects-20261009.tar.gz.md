# SysV varargs descriptor effects: compiler evidence

Raw: `results/sc-varargs-effects-20261009.tar.gz`. Key data: [sc-varargs-effects-20261009.tar.gz.001.csv](sc-varargs-effects-20261009.tar.gz.001.csv), [sc-varargs-effects-20261009.tar.gz.002.csv](sc-varargs-effects-20261009.tar.gz.002.csv), [sc-varargs-effects-20261009.tar.gz.003.csv](sc-varargs-effects-20261009.tar.gz.003.csv), [sc-varargs-effects-20261009.tar.gz.004.csv](sc-varargs-effects-20261009.tar.gz.004.csv), [sc-varargs-effects-20261009.tar.gz.005.csv](sc-varargs-effects-20261009.tar.gz.005.csv).
The original observations, saved summary/check fields and
previous analysis's technical details remain in CSV. This review ran no
compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved outcome |
| --- | --- | --- |
| Source x86-64 SysV varargs descriptor memory effects | 0 credited; WK result pending in this record | KVM differential pending; saved compiler suites and guarded/merged builds pass. |

## Current result and open problems

The [CSV](sc-varargs-effects-20261009.tar.gz.001.csv) shows before/guarded unassigned effects and resolved varargs sites, writers and CORE names. Against baseline `ca619493`, only varargs descriptor writes are removed: fields, call targets, callback arguments, static bindings, other unknown writes and canonical inputs remain unchanged. The same new control refuses against the baseline. Source intrinsics remain intact. Callback overlays, copy reads, overruns, unsupported ABIs and unlowered IR calls remain open; known field sets and static bindings remain open. The first indirect-call suite failure and later successful suite remain distinct observations. No compiler result grants pointer authority, executes a guest or establishes whole-image admission.

The extracts preserve selected observations and source coordinates; identical
repetitions retain occurrence/first-last information without their full order.
Artifact/ELF classifications remain build diagnostics. No saved success token
extends the workload oracle or establishes concurrent behavior or BusyBox.

## Retention

The raw was removed after its earlier analysis and companion CSVs were
pushed, as recorded in [INDEX](INDEX.md). Historical raw paths identify the
original run; this condensation uses the published extract and claims no rerun.
