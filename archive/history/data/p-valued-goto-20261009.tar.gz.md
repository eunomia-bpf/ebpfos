# Valued assembly goto: compiler record

Raw: `results/p-valued-goto-20261009.tar.gz`. Key data: [p-valued-goto-20261009.tar.gz.001.csv](p-valued-goto-20261009.tar.gz.001.csv), [p-valued-goto-20261009.tar.gz.002.csv](p-valued-goto-20261009.tar.gz.002.csv), [p-valued-goto-20261009.tar.gz.003.csv](p-valued-goto-20261009.tar.gz.003.csv), [p-valued-goto-20261009.tar.gz.004.csv](p-valued-goto-20261009.tar.gz.004.csv).
The original observations, saved summary/check fields and
previous analysis's technical details remain in CSV. This review ran no
compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved outcome |
| --- | --- | --- |
| Valued `asm goto` returns source registers and the successor separately; register SETcc preserves other bytes and flags | 0 in matched image replay; no WK admission credit | Saved host controls and the separate [KVM record](p-valued-goto-kvm-setcc-20261009.tar.gz.md) report 1,024 final native/eBPF pairs with zero differences. |

## Current result and open problems

The initial native flag-output comparison had 305 differences. Its saved attribution is that Clang did not materialize flag outputs on indirect successors; the revised representative writes explicit SETC before branching. The failed attempt remains in CSV. Matched image replay changes no sites/functions; all three CORE hubs remain blocked. Exception type-20 word-load recovery, source result/context semantics and fault execution remain unresolved. Compiler replay is diagnostic, without stock credit for Linux functions.

The extracts preserve selected observations and source coordinates; identical
repetitions retain occurrence/first-last information without their full order.
Artifact/ELF classifications remain build diagnostics. No saved success token
extends the workload oracle or establishes concurrent behavior or BusyBox.

## Retention

The raw was removed after its earlier analysis and companion CSVs were
pushed, as recorded in [INDEX](INDEX.md). Historical raw paths identify the
original run; this condensation uses the published extract and claims no rerun.
