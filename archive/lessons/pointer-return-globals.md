# Pointer-return functions could not be BTF-global

A function that returns a pointer cannot simply be promoted to a BTF-global unit in the recorded stock verification path. Its safety facts may have to come from its caller.

## What happened

The original index cites the first `memcpy_orig` and `memset_orig` loads. The [assembly batch archive](../history/2026-10-08-assembly-batch-before-short-report.md) and [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) distinguish global checks from static caller-context helpers; [BPF ABI history](../history/2026-10-10-v-verifier-rounds.md) records pointer-result barriers. These are historical verifier facts, not execution by this documentation lane.

The 2026-10-10 [scalar-record ABI control](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md)
exposed a separate static-helper limitation. At a source-valid caller's stack
packet, stock checking followed the compiler-generated null-packet exit,
which returns zero, then rejected the caller's result dereference with
`R0 invalid mem access 'scalar'`. Zero eBPF cases executed. The revised control
observes return nullness through a compiled export and argument effects;
4,096 pairs match, but heap behavior and pointer reads are unproved. Both
controls remain under `results/v-allocation-abi-20261010/` (`generic/` and
`generic-published/`); this step adds no pointer contract or verifier rule.

## Root cause

The separate [ab5f03a2](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658) 2026-10-10 control is already static; that visibility alone does not eliminate a generated path returning scalar zero. Its real recorded failure is `R0 invalid mem access 'scalar'` at the consumer, with zero executed BPF cases in `generic/`. The revised control's six-word equality and return-nullness observations in `generic-published/` deliberately leave heap contents and dereferences untested. These are different outcomes, not evidence that the original pointer consumer was repaired. [Actual failure and revised comparison](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

Inference: making every function external was treated as enough for independent verification, while pointer-return contracts require context the global rule does not accept.

## Options and trade-offs

Keeping the function static preserves caller-derived pointer provenance but couples admission to callers and can duplicate checks. Inlining removes that boundary with code-size cost. A generic offset/result ABI may preserve values for a closed source protocol, but must prove origin and lifetime rather than converting arbitrary scalars into pointers. It adds compiler effort and possible loads; stock acceptance and native differential behavior remain required by P3/P4.

## Decision and rule location

[Design Loading and linking](../../docs/design.md) uses global members where independently verifiable and static members otherwise. [WK protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) excludes static checks from claimed global admission.

## Notice it early

Inspect return kinds before selecting global linkage. Keep caller-context evidence separate from named independent checks.

For a static pointer-returning call, inspect every emitted return path, including compiler-created packet-error paths, before treating the result as dereferenceable. Compare actual dereference tests separately from nullness and argument-effect controls. [First and revised fixture scopes](../../experiments/v-verifier/ALLOCATION-ABI-20261010.csv).

## Related lessons

[bpf call abi](bpf-call-abi.md), [global verification attribution](global-verification-attribution.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md).

## Native imports retain their pointer prototype, 2026-10-12

The [definition-input control/CSV](../../experiments/v-verifier/DEFINITION-PARAMETERS-20261012.md)
reaches libbpf after mounting sysfs, then fails because ABI normalization
describes native `bpf_rdonly_cast`'s result as an integer. A `.ksyms`
declaration is a native kfunc import, not a compiled global subprogram;
`normalizePointerResultABI` now preserves its actual result type. The host
control checks both native pointer and ordinary compiled scalar descriptions,
with identical instructions. The original incompatible-prototype failure and
subsequent missing-GPL control refusal are retained under
`results/v-definition-parameters-20261012/raw.tar.gz`. This repair adds no
returned-object authority and changes no verifier rule or budget. The [composed-loop differential/CSV](../../experiments/p-asm-files/composed-source-loops-20261020/analysis.md) repeats missing GPL metadata after unit extraction discards an unreferenced source marker. Its isolated entry helper now supplies the same GPL load metadata as the normal measurement driver when no license section survives; existing license sections remain intact.


The 2026-10-14 [single-symbol result control/CSV](../../experiments/v-verifier/SINGLE-SYMBOL-NATIVE-20261014.md)
recurs earlier in source preparation: `rwsem_wake` already has an i32 single
argument selector when native imports are bound. Restoring its source pointer
result with unchanged matching arguments lets both actual callers compile;
they still reject a per-CPU write. Preserve the earliest source result ABI and
the existing caller decoder, and refuse shortened arguments or multiple symbols
rather than inventing native arguments. The generic differential needs its own
named global observer: export linkage alone did not establish an independent
check. Its first 32 MiB verbose log overflow executed no BPF cases; retaining
64 MiB repaired diagnostic storage without changing verifier limits.


The October16 [retained scheduler regression pair](../../experiments/p-asm-files/native-callback-20261016/regressions.csv) shows `pick_task_idle` changing from scalar read helpers plus `inttoptr` to a guarded typed `rq->idle` load. WK062409 rejects its `untrusted_ptr_or_null_` return at instruction12; the earlier retained body was admitted. Merely labeling the result ABI scalar does not change the verifier register kind. Reverting the typed read to scalarized bits would discard the newly preserved fact, so this audit leaves the typed-result ABI unresolved. Exact old/new IR hashes, compressed bodies and WK verdict are cited in that analysis; no new load or recovery is claimed.

The [October20 RT iterator batch and CSV](../../experiments/rt-live/iterator-batches-20261020/analysis.md) separates private pointer-result closure admission from exported entry eligibility. Preparing `bpf_iter_num_next` refuses `replacement_result_not_scalar_or_void`; its pointer must not be relabeled scalar to obtain publication. The constructor/destructor prepare, verify and publish through the ordinary framework: a BPF iterator caller reaches both entries 18,432 times, with 9,216 cases matching a separate native Linux boot. This establishes writable argument transport for those two existing exports, not a replacement boundary for the pointer-returning export or a new linked name.

The [compiled argument/NULL result ABI and CSV](../../experiments/p-asm-files/finite-argument-results-20261020/analysis.md) preserves original pointer identities by returning a selector and decoding existing caller arguments. Separate-unit adaptation must match both logical source types and retained input transport; current BTF byte views can differ without changing register values. Remove pointer-only `returned` attributes from scalar calls and declarations. The changed-transport negative control and original numeric-iterator KVM/native pairs exercise these traps. Address-taken, native and fixed-register interfaces remain excluded; this private compiled ABI does not establish runtime publication of a pointer-result export.

The [fixed data-result ABI and CSV](../../experiments/p-asm-files/static-symbol-results-20261020/analysis.md) requires actual source data at each decoder: external symbols use ordinary linker declarations, and only address-insignificant private constant sequences may be copied. Two initial refusals exposed function-table declarations retaining an input pointer that the provider had erased. Preserve pointer-bearing source interfaces. The [packet/result follow-up and CSV](../../experiments/p-asm-files/packet-symbol-results-20261020/analysis.md) now allows scalar-only packets and composes fixed-data/NULL results with the existing checked input adapters. Prove both adaptations on a caller-module copy before mutating real calls; physical argument-result indices cannot cross layouts. Its old BPF caller fails a scalar dereference and earns no execution credit; only the admitted transformed caller matches the separate native oracle.
