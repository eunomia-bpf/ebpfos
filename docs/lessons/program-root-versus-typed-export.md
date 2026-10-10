# Publication selected the load root instead of the typed implementation

An object can stock-verify and pass compiler interface checks while the runtime selects the wrong function from it. A context admission root that returns zero is not the source's typed implementation; relying on one literal helper name broke that distinction after unit assembly namespaced the exports. [LK entry-only report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

On 2026-10-05, LK assembled an actual P caller/continuation unit with a helper named `ebpfos_entry_<hash>`. Both its assembled and whole-module objects loaded, representing **one unique source fixture**, and the assembled object passed binary export/image checks. The retained L1 image recognized only `ebpfos_function_entry`, so it published the zero-return context root; the native differential failed. The original-name whole-module path passed 10,000 comparisons. No workaround or execution credit was assigned to the failing assembled object. Raw: `results/lk-entry-only-20261005.tar.gz`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

[0834995e](https://github.com/eunomia-bpf/ebpfos/commit/0834995e) added a BTF declaration marker for global typed helpers, consumed by kernel `26081f95a`. The new diagnostic image passed **30,000 comparisons** across namespaced and original-name paths. Five controls stock-loaded but publication refused ambiguous markers, unequal return widths, parameter markers, static helpers and marked roots with **EPROTOTYPE**. Eight successful loads still represented **one unique source fixture**, with zero BusyBox gain. Raw: `results/lk-typed-export-20261005.tar.gz`. [LK typed-publication report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

On October 5 [90038c37](https://github.com/eunomia-bpf/ebpfos/commit/90038c37), paired with kernel 09ec4fd40, exposed a different wrong selection in the [whole S report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md): the tagged selector treated an untagged RAW_TRACEPOINT context root named ebpfos_function_entry as a native typed export and rejected publication with EPROTOTYPE. Legacy-name recognition was restricted to TRACING exports; explicitly tagged exports retained their existing contract checks. Failed guest #89 and passing #90 remain in `results/s-pointer-channel-binding-20261005.tar.gz`. The repaired suite covered 50 positive stock loads, seven expected rejects and pointer/NULL/owned/fault/drain controls, with no BusyBox running-count gain. Literal-name fallback is simple but cannot distinguish program roots from typed callable exports; checking program role/type with the real marker adds little metadata work and avoids changing instructions or source pointers. Test an untagged root sharing the conventional name with an actual typed helper. These retired native publication controls do not prove today’s complete compiled linking.

## Root cause

Assembly changed ELF/debug names while the runtime's selection convention remained tied to the producer's old literal name. Compiler object compatibility did not establish which implementation publication would call. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Preserving one fixed name works for a single entry but collides across exports. Falling back silently to a root can produce a valid call with the wrong Linux result. An explicit checked function identity supports namespacing with modest metadata/loader effort; ambiguity and wrong callable contracts must refuse. Marking a helper does not grant verifier admission or measure call performance. These are historical native-transport trade-offs; today's compiled direct calls need the same agreement on actual exported targets without restoring a native bridge. [Archived linker design](../history/toolchain-before-end-state/component_link/README.md), [design](../design.md)

## Decision and rule location

The historical runtime selected checked marked typed helpers and refused invalid markers. That native mechanism is retired. Today's [design Loading and linking](../design.md) binds actual compatible compiled exports and publishes their complete replacement; [AGENTS.md](../../AGENTS.md) requires real execution evidence. General compiled linking/publication remains open.

## Notice it early

Test the actual multi-entry assembled object through publication and compare nonzero source results. Separate root and implementation ABIs, and include missing, duplicate and misplaced selection metadata. Contract checks and successful stock load cannot replace the invocation oracle. [LK reports](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)
