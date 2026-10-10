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

The historical linker coalesced only equivalent retained copies and kept explicit authoritative definitions decisive. Today's [design](../design.md) requires complete source closure and measured loaded-program placement; native fallback is retired. General compiled closure and sharing performance remain open. [Implementation plan](../implementation.md)

## Notice it early

Link two genuine cuts sharing a helper, then vary its body and callback inventory independently. Check unchanged caches, source results and actual kernel function-info copies, rather than multiplying fixture loads into unique function counts. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)
