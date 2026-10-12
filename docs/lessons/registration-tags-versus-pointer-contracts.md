# A registration marker was mistaken for a pointer contract

A function's BTF registration tag can describe how it is exposed without changing its C argument types. Treating every declaration tag as an unsupported pointer contract blocked recovery of a complete source pointee; recovering it too early also failed when dispatch later recreated the old forward-only declaration. [I Step 45](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## What happened

[7be0c44c](https://github.com/eunomia-bpf/ebpfos/commit/7be0c44c), 2026-10-05, distinguished the function-level `bpf_kfunc` marker from parameter contracts. The 2026-10-06 replay of `call_timer_fn` exposed `acpi_thermal_zone_device_hot` with a forward-only `thermal_zone_device`, while the matching native prototype described its **992-byte /33-member record**. Early recovery worked, pruning discarded the declaration, and dispatch recreated the original incomplete prototype from candidate metadata. Late recovery restored the complete record. [I Step 45](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

The full-chain host regression retained four cases: plain/registered imports recovered, unknown contracts/wrong LLVM ABIs did not. Executable sections and native BTF stayed unchanged; repeated recovery was idempotent. Ten exact objects from the matching current recipe were stock-load attempted in four-vCPU KVM: zero prototype/variable-resolution failures, but **zero admissions**, with five kernel-call-count failures, three recursion failures and two `_printk` varargs failures. Raw: `results/i-native-prototypes-20261006.tar.gz`. This was a subset load diagnostic, without composition or a new full-cohort result. [I Step 45](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

The earlier 2026-10-05 [23730fa0 call-parameter report](https://github.com/eunomia-bpf/ebpfos/blob/251d6147/experiments/v-verifier/BTF-KFUNC-MARKER.md) exempted function-level registration markers first. The [97dd32bf full import replay](https://github.com/eunomia-bpf/ebpfos/blob/97dd32bf/experiments/v-verifier/BTF-REGISTERED-IMPORTS.md) states that imports still rejected every tagged FUNC until `7be0c44c` used the same annotation predicate there. It recovered 143 additional import occurrences in 21 matching roots, with unchanged 747/20 admissions and zero composed gain. The original image had zero such registration markers and retained 784/9. Parameter/value/unknown annotations and mismatching actual LLVM ABIs remained unsupported. Raw: `results/v-btf-field-access-20261005.tar.gz`. Early controls must test each consumer rather than infer that a predicate repair reaches every later stage.

## Root cause

The type pass conflated registration metadata with semantic argument annotations, and the pipeline assumed an earlier type repair survived declaration reconstruction. The reported replay identifies both failures. Metadata describing a complete record still supplies no memory authority. [Archived dispatch/type-recovery design](../history/toolchain-before-end-state/indirect/README.md)

## Options and trade-offs

Rejecting all tags conservatively blocks legitimate complete descriptions. Ignoring all tags loses Linux user/RCU and verifier argument contracts. Recognizing the registration marker's role while retaining unknown-contract and ABI refusals requires precise binary BTF handling. Repeating recovery after dispatch costs a pass but repairs the actual emitted declarations; a one-time early pass is cheaper and insufficient here. None makes recursion, varargs or unauthorized native calls stock-admissible. [I Step 45](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

## Decision and rule location

The historical recipe completed BTF after dispatch without changing instructions or granting pointer capability. Native imports are retired. Today's [design](../design.md) still requires accurate source types, real contracts and stock admission of complete compiled closure. [AGENTS.md](../../AGENTS.md) prohibits weakening verification. Complete pointee access and call-graph admission remain open.

## Notice it early

Exercise discovery, early recovery, pruning, dispatch reconstruction and final BTF emission in normal order. Pair a registration-only positive with unknown parameter-contract and wrong-ABI negatives; inspect final binary BTF and retain downstream rejection. [I Step 45](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md)

The [October 12 copy-contract application/CSV](../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) recurs on blanket annotation exclusion: a source parameter already carrying U’s checked `arg:nonnull` lost size discovery, and the register-role adapter refused it as unknown. The adapter now retains this compatible precondition alongside the original size/read-only contract, using U’s analysis rather than a second inference. Nullable and non-null variants remain distinct; unknown/domain-conflicting tags still refuse. Twenty-six role controls, the original user-copy call and two complete-source caller sets pass; 2,048 separate-native copy pairs match, with no original admission credited before WK measures.

The same [copy-contract report/CSV](../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) tests the production ordering: MC register variants precede U’s unit inference, so a grounded private caller gains its fact too late for its already selected variant. Schedule U’s unchanged complete-source analysis before assembly lifting and retain the later recheck. Private C callers also need the existing source-span descriptions for the register adapter; their tags supply no memory authority. The early/late and zero-length NULL controls preserve instructions and keep nullable variants distinct; 29 controls and 2,048 separate-native pairs pass. The initial control lacked a private buffer-size contract and correctly refused `unknown pointer role`; nonnull evidence alone supplies no extent. Raw `results/v-copy-nonnull-order-20261012/` retains both attempts.
