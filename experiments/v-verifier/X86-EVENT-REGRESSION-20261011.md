# `is_x86_event`: typed-chain regression remains open

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing typed-object parameter lowering | 0; WK's `0326` checkpoint loses one previously admitted body, `is_x86_event`. Repair remains open under the pointer-work hold | No new run; diagnosis uses WK's saved KVM logs |

The independent source-unit hash is unchanged. The old loaded body uses
scalar-address reader calls; the current body uses a stock untrusted
`perf_event` argument and a typed `pmu` reload. Both use the source offsets:
152 for `event->pmu`, then 88/92 for `type`/`capabilities`. The current verifier
keeps the reload `untrusted_ptr_or_null_pmu` and rejects the first field read.
Linux has no intervening NULL test here. Multiple frozen compiler artifacts
changed; this identifies the changed lowering, not exclusive commit attribution.

Recovery needs the approved model's checked field/phase evidence. A local
nonnull assertion, inserted check, or return to scalar-address readers would
not establish that evidence. No product rule, field annotation, pointer/write
contract or per-CPU code changed. Pointer rules are deferred while this regression
is unresolved; the earlier `bad_inode_rename2` repair is pushed and awaits WK.

U's saved all-writer table records two `perf_event.pmu` writes: one NULL and
one maybe-NULL, both in `perf_try_init_event`; its effective fact is nullable.
The source resets `event->pmu` to NULL on the initialization error path
(`kernel/kernel/events/core.c:13118`). A blanket field annotation would
contradict that writer; recovery needs a checked phase fact. This readback
uses `results/u-nullable-store-20261010.tar.gz`'s `image-nullability.tsv` and
`image-pointer-authority.tsv`, already covered by U's
[analysis/CSV](../u-imports/pointer-field-facts-20261010.md); no new run.

Evidence: `results/wk-early-ready-20261011T0326/` (prior verifier/verdict,
`kvm/0.tar.gz`, selected per-function table), and WK `020934`'s
`units/210.bc.gz`. These are existing WK results, already published with its
[analysis/CSV](../../docs/history/wk-runs/wk-early-ready-20261011T0326.md).
No independent batch, KVM load, or source execution was launched.
[Diagnosis data](X86-EVENT-REGRESSION-20261011.csv).
