# Equivalent retained helper definitions collided

Separate per-function caches can contain the same required private source helper. Linking both definitions literally produces a multiply-defined symbol; selecting one by name alone can conceal changed source code or callback metadata. [LK shared-private-body report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

On 2026-10-05, two actual U cut units retained a helper whose image address lacked native FUNC BTF. The previous linker refused `helper: symbol multiply defined`. [0db231f4](https://github.com/eunomia-bpf/ebpfos/commit/0db231f4) compared definitions with LLVM's function comparator after mapping references into the destination type/symbol space, required non-debug producer metadata to agree, and retained one equivalent definition. Changed helper bodies and actual changed callback inventories still refused; an explicitly selected helper used its authoritative unit. Raw: `results/lk-shared-retained-20261005.tar.gz`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

Thirty-six host comparisons checked results and shared constants. A separate ordinary two-entry object loaded in four-vCPU KVM and passed **48 result comparisons** on CPUs 0–3: **three unique fixture functions /four actual program copies**. An earlier NET-disabled guest admitted both programs but refused test-run. Across three attempts six program loads still represented the same three functions. No native publication, BusyBox substitution or per-call performance measurement was established. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## Root cause

The unit cache duplicated source definitions needed for individual closure, while component assembly assumed each retained definition had a distinct owner. Inference: name identity alone was too weak to merge the caches safely; LLVM object identity alone was too strong to recognize equal separately parsed bodies. [0db231f4](https://github.com/eunomia-bpf/ebpfos/commit/0db231f4), [archived linker design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Requiring an authoritative helper unit is conservative but adds preparation and may require recovering absent public contracts. Keeping one arbitrary cache is cheap but can change Linux behavior. Comparing actual bodies, ABIs, source layouts, constants and producer metadata takes compiler effort and permits exact duplicates to share one ELF definition; unmatched metadata still causes conservative refusal. One ELF definition can nevertheless become one copy per loaded entry program, so this does not prove execution sharing or a speedup. Genuine recursion still faces the stock verifier. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md)

## Decision and rule location

The historical linker coalesced only equivalent retained copies and kept explicit authoritative definitions decisive. Today's [design](../../docs/design.md) requires complete source closure and measured loaded-program placement; native fallback is retired. General compiled closure and sharing performance remain open. [Implementation plan](../../docs/implementation.md)

## Notice it early

Link two genuine cuts sharing a helper, then vary its body and callback inventory independently. Check unchanged caches, source results and actual kernel function-info copies, rather than multiplying fixture loads into unique function counts. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)


## Scheduler CPU-helper composition, October16

The [current WK gap/CSV](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-134827/analysis.md) records33 actual component-link refusals naming __ebpfos_cpu_native____perf_sw_event;22 are in the compiled-but-unlinked set and11 are already linked under another runtime recipe. Newly emitted __schedule is among the22. These are unchecked body-preparation failures, not verifier rejections. U/SCH need the actual source/physical contracts and body/metadata equivalence (or legitimate unit-private identity) when repairing this one generic helper-import class. Repeated spelling alone does not prove equivalence, and dropping a real callee or inserting a dummy body cannot close it. Exact33 census rows,22 named gap errors and retained real units identify the scope without claiming any rule is already fixed.


The [8459-interface refresh/CSVs](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/analysis.md) records the same22 CPU-helper names at their next stops:20 now dependency-not-compiled,__schedule now fails compilation for missing live Linux storage, and force_compatible_cpus_allowed_ptr reaches a different duplicate (__ebpfos_storage_native____ratelimit). None gains own admission. Preserve the earlier collision obligation when an earlier stop masks it; fewer observed linker errors do not establish equivalent-body coalescing. The complete827-name comparison finds2 new initstub compilations but3 lost scheduler-logic compilations, with own/closure unchanged. Compiler, guest and native boundary all change, so this census does not isolate which input caused the losses.


SCH's [provider join/CSVs](../archive/experiments/sch-file-link/cpu-helper-joins-20261016/analysis.md)
checks the complementary only-needed LLVM path: strong generated helpers can
silently share a body even when their physical ABIs agree. A host control
reproduces a wrong result/store with the previous join. Preserve separate
unit-local implementations, including their global contracts and debug records;
refuse duplicate private identities whose escaped addresses prevent separation.
The shared compiler-role header identifies current and retained CPU/storage
producers. This prevents the demonstrated merge; the20 runtime preparations
are unchanged and exercise no current CPU/storage-helper collision. Their10
emitted offers all refuse in KVM; no Linux admission gain is attributed to the
control or to fewer earlier-stop rows in a different WK census.

The October17 [WK8-offer composition/CSVs](../history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/entry-arrival.md) observes both failures in real saved units:LLVM only-needed selection can leave an earlier supplied provider unimported when its use appears in a later input;linking all definitions then collides on generated CPU helpers. The existing compiled-unit C++ linker retains all716 selected definition occurrences with their private identities/contracts. All8 complete graphs still refuse CPU symbolic-source relocation before KVM,so this packaging repair adds0 links/admissions. Earlier attempts remain separately compressed under results/wk-sched-compiler-refresh-20261016T234507Z/sched/entry-arrival/.

The [October 29 L2 repair](../../experiments/v-linking/l2-fix/analysis.md) keeps each caller's private bodies in its own object. The frozen W2 kernel rejects local recursive calls, and its stack walk also follows function-address references. A self callback passed to a native iterator left that walk cycling before publication. Source extraction now refuses cycles through both local calls and local function addresses as one whole component; calls outside the component retain their native boundary. Direct, mutual and callback-cycle fixtures exercise the rule. The completed trusted W2 transaction establishes publication and restoration, without a verifier safety proof.
