# Mixed plugins can select an older inline helper

A scoped replay that changes a shared header in one plugin can still call a
helper emitted by an older plugin loaded first. C++ inline functions may
appear as exported weak ELF symbols; source changes in the later plugin
therefore need not determine the executed helper.

The [October 20 SHA policy evaluation/CSV](../experiments/eval/agent-sha-cost-20261020/analysis.md) retains a test-only recurrence: a native ctypes differential test used a synthetic helper named `step`, also exported weakly by libc as `step@GLIBC_2.2.5`, and exited with SIGSEGV. Symbol interposition is the inferred cause; renaming the helper `wk_round_step` passes 132 result comparisons and selected-loop checks. The failed source/log and symbol readback remain compressed. No compiler policy, application object or KVM result changes.

## What happened

On 2026-10-10, [05f8da2a](https://github.com/eunomia-bpf/ebpfos/commit/05f8da2aa3f0adf9cc0283e2976ae81742e8e004) published the preliminary diagnostic and final isolated argument classifier.

The [integer-field ABI control/CSV](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md)
retains this host diagnostic in
`results/v-integer-observations-20261010.tar.gz: mixed-plugin-diagnostic/`.
The preliminary shared-terminal change converted `bpf_image_ksym_init` when
its argument plugin ran alone, but left it unchanged with the older type
plugin first. `plugin-symbols.json` records the weak helper exports. Symbol
interposition is the inferred cause of that difference; it was not a stock
rejection of a converted prototype.

The 2026-10-10 CR3 family replay paired a frozen binding plugin with a new
assembly plugin and crashed with LLVM's `out of memory`. Its stack crosses
`koperation_data::encode` in the old plugin and `opcodeEncodings` /
`lookupBoundOpcode` in the new one. Rebuilding the binding plugin from the
same header snapshot removes the crash; the family then executes 1,024
matching KVM pairs. Mixed helper definitions are the inferred cause, not a
traced dynamic lookup. Both scoped compiler arms use that same rebuilt
binding plugin. Evidence: `results/p-combined-cr3-20261010.tar.gz`,
`differential/lift.log`, `compiler-snapshot.tar.gz` and
`differential-matching/`; [counts](../../experiments/p-asm-files/combined-cr3-20261010.csv).

## Root cause

The shared helper's source and the helper selected by a process containing several plugins could differ. Weak exports plus standalone/combined behavior support the interposition diagnosis, but do not directly trace every dynamic symbol lookup. A standalone success therefore cannot establish the combined process's actual rule. [Retained diagnostic](../../experiments/v-verifier/INTEGER-FIELD-OBSERVATIONS-20261010.md).

## Options and trade-offs

Rebuilding all header consumers would make a coherent candidate but expand
this rule into pointer-read analysis. The final change instead adds a
separate terminal consumed only by the argument classifier; the original
shared terminal is byte-for-byte unchanged. The mixed pipeline then changes
the prototype, and the scoped stock KVM check accepts it. This preserves the
held memory-model work while retaining source stores and effects. WK alone
measures the whole-image delta.

Explicit symbol isolation or internal linkage is another possible compiler integration choice, with ABI/build effort and a need to check every consumer. Blindly rebuilding frozen neighbors would also change the experiment's scope. The chosen separate terminal preserves the actual Linux stores and logical types, keeps pointer-read analysis and the held memory-model work unchanged, and changes no stock rule. It fits [Design P2/P4/P9](../../docs/design.md); no helper-isolation runtime cost or speedup was measured.

The later CR3 control chooses the other option: rebuild the binding plugin
from the assembly plugin's header snapshot, then use that same rebuilt plugin
in both scoped arms. This costs an additional host build and changes a frozen
neighbor, which the [assembly report](../../experiments/p-asm-files/BATCH.md)
states explicitly. Holding that neighbor equal between arms limits the
comparison to the new matcher; it does not prove which dynamic lookup caused
the earlier allocation crash. Treating the crash as guest memory exhaustion
or a stock rejection would misidentify the phase. A coherent compiler process
supports source fidelity without changing verifier semantics or measuring a
runtime gain.

## Decision and rule location

[integer_field_observations.h](../../tools/componentizer/idioms/integer_field_observations.h) and its sole argument-classifier consumer own the separation. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns accurate source/build/guest attribution; source equality alone does not identify the helper that ran.

The CR3 replay's coherent plugin rebuild belongs to its retained compiler
snapshot, not a new global admission gate. The [combined-site rule](combined-cr3-source-site-contract.md)
owns its source operands and separate canonical/retained-image evidence.

## Notice it early

When freezing other passes, inspect their exported helper definitions as
well as the pass list. A successful standalone pass does not identify which
helper a combined process called. The compiler rule lives in
[integer_field_observations.h](../../tools/componentizer/idioms/integer_field_observations.h);
no verifier or new memory contract was introduced.

## Related lessons

[Integer-field value transport](integer-field-address-bits-versus-pointer-authority.md), [prototype helper shadowing](../../docs/dev/lessons/px2-prototype-helper-import-shadowing.md), [frozen compiler inputs](../../docs/dev/lessons/frozen-compiler-header-layout.md#partial-source-snapshot-mixed-headers), [materializer lookup](materializer-method-hid-body-helper.md), [combined CR3 site](combined-cr3-source-site-contract.md).

## Saved hub pipeline recurrence, 2026-10-09

The [hub-effects recovery](../history/data/sc-hub-binding-effects-20261009.tar.gz.md) preserves both baseline and candidate aborts in `InlineBindings::bind`, before SC lowering. `dependency-failure.json` identifies newly compiled SC headers mixed with old assembly/KOperation plugins; rebuilding those dependencies from the same frozen compiler tree succeeds. Saved commands, plugin hashes, failed stack traces and successful process exits remain in the [inspection extract](../history/data/sc-hub-binding-effects-20261009.tar.gz.inspection.001.csv). This observed mixed-process failure does not trace a weak-symbol lookup, so symbol interposition remains an explanation rather than a proved cause. The host repair supplies no Linux admission or guest-equivalence gain; every field/static binding stays open.

## Reader analysis recurrence, 2026-10-14

The [six-reader comparison/124-body CSV](../../experiments/v-verifier/NUMERIC-RESULT-READERS-20261014.md) first compiles the changed `chainReads` consumer but observes the old prototypes in a combined process. `nm -D` finds exported weak copies in `types.so`, `loop-counts.so` and `arg-packets.so`. Rebuilding all three from the same saved header changes all six reader prototypes and recovers two independent bodies. Symbol interposition explains the mixed result, but no dynamic binding trace was collected. A concurrently changed live pipeline also requests `ebpfos-source-loop-iterators` from the old frozen plugin and refuses before KVM. The final scoped recipe uses the previous saved stage list; raw retains both failures. The broad address suite's `indexed_forward` assertion fails identically before/after and remains unresolved.
