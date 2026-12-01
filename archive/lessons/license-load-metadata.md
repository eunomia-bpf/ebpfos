# Compiler-owned references need LLVM liveness

The [October 13 sorting comparison/CSV](../archive/experiments/sc-static-calls/LOCAL-RECORD-FALLBACK-20261013.md)
repeats this trap in a bounded source query: GlobalDCE drops metadata-only
binding targets, then WK extraction asserts on a null ValueAsMetadata.
The diagnostic now retains every referenced global during selection, removes
the temporary retention list, and restores retained source data attributes
before analysis. Both 22-function extractions then complete. Raw failure and
corrected reader remain in `results/sc-helper-parameter-types-20261013/`.

Load metadata can be required by the kernel even when no executable instruction references it. Treating the compiler-emitted GPL license as an ordinary coalescible constant allowed GlobalDCE to remove it from a linked program. [LK C++ scalar-entry report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## What happened

[dfd06b02](https://github.com/eunomia-bpf/ebpfos/commit/dfd06b02), 2026-10-05, repaired component unit merging that made license data ordinary linkonce constants and then lost the GPL marker during GlobalDCE. The same integration found cloned entry debug scopes losing parameter names, causing **Invalid arg#1** and libbpf dropping optional BTF; that metadata problem is covered by [debug type recovery](debug-type-recovery.md). License retention and parameter descriptions were fixed in C++, without changing source bodies or verifier rules. Raw failures: `results/lk-cpp-slots-20261005/{host-before,kvm,kvm-fixed,kvm-final,kvm-epochs}/`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The final four-vCPU KVM scalar fixture required accepted kernel BTF, loaded two entry programs per epoch and passed replacement/rollback: **two active /six cumulative programs**, still **three unique fixture members**. It used the existing native L1 slot device and supplied **zero BusyBox substitutions**. These joint integration results do not isolate a performance benefit from retaining the license. Raw: `results/lk-cpp-slots-20261005/kvm-reload/`. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

The separate 2026-10-05 [f0c2ba5e unified slot trial](https://github.com/eunomia-bpf/ebpfos/commit/f0c2ba5e), [whole V record](https://github.com/eunomia-bpf/ebpfos/blob/f0c2ba5e/experiments/v-verifier/BTF-UNIFIED.md), exposed six non-GPL restrictions after entry-only `internalize,globaldce` deleted the already emitted license. The old test's manual license whitelist concealed the production pipeline's loss. `appendToCompilerUsed` retained the generated license, and the test inspected the real public-API pipeline's `GPL` section. Thirteen objects retained identical executable sections; stock admissions moved five→six, adding `rcu_is_cpu_rrupt_from_idle`. The other five license failures reached later readonly or denied-operation failures. Three complete four-vCPU KVM batches covered 39 loads; no composed execution or type-recovery gain was claimed. Raw: `results/v-btf-unified-20261005.tar.gz`.

## Root cause

The SC [per-CPU initializer check](../archive/experiments/sc-static-calls/PERCPU-INITIALIZERS-20261011.md),
2026-10-11, reproduces the same retention problem for callback source effects.
A function referenced only by initializer metadata loses `hasAddressTaken`
and is deleted by `GlobalDCE`; retaining its original symbol reference with
`llvm.compiler.used` preserves both. The paired C++ controls also round-trip
the initializer through bitcode and keep erased code bits protected.
Raw `results/sc-core-addresses-20261011.tar.gz`; adjacent CSV records both
negative and positive liveness controls. These compiler checks establish no
new kernel admission or execution.

Optimizer reachability is defined by IR uses, whereas loader-required metadata has external consumers. The report identifies linkonce merging followed by GlobalDCE as the mechanism; inference: the merge failed to preserve that external retention obligation. [dfd06b02](https://github.com/eunomia-bpf/ebpfos/commit/dfd06b02), [archived linker design](../history/toolchain-before-end-state/component_link/README.md)

## Options and trade-offs

Disabling GlobalDCE preserves unused metadata but also retains unrelated source bodies and storage, increasing code size and verifier work. Preserving compiler-owned load metadata explicitly keeps ordinary optimization available with little cost. Choosing an unrelated license string or removing restricted calls changes the input's loading contract or Linux behavior. Rebuilding the ELF after code generation adds a second product transformation and is excluded by today's compiler design. [Archived public-API/metadata retention](../history/toolchain-before-end-state/component_link/README.md), [design](../../docs/design.md)

## Decision and rule location

The linker retained compiler-emitted license data while coalescing constants, and exposed required load data in its public API output. The native slot mechanism is retired; loader-required metadata must still survive normal LLVM emission under [design Compilation and Loading and linking](../../docs/design.md). [CONTRIBUTING.md](../../CONTRIBUTING.md) requires stock admission of the actual object.

## Notice it early

Run actual unit merging, internalization and GlobalDCE, then inspect the resulting license section and submit that object. Pair object opening with kernel BTF acceptance and actual stock loading; a successful host link cannot establish the metadata survived. [LK report](../history/toolchain-before-end-state/lk-native-routes/STATUS.md)

## Recurrence: aggregate initializer metadata during extraction

On 2026-10-11, the [SC global-contract comparison](../archive/experiments/sc-static-calls/GLOBAL-CONTRACTS-20261011.md) found a distinct layer of the same liveness problem: after remapping `{ ptr @callee, i64 42 }`, `GlobalDCE` deletes that aggregate constant's metadata-only use and leaves `!{null}`, even though the referenced callee remains in the unit. Retaining a target symbol alone therefore does not retain its enclosing initializer constant. A pre-cleanup module print and post-cleanup bitcode readback isolate this step in raw `results/sc-global-contracts-20261011/` (compressed archive cited by the report); the CSV separates the intermediate failure from final controls.

The extractor now attaches remapped global source metadata after dead-global cleanup, including declarations and newly referenced objects' real initializers. Weak value handles avoid dereferencing globals removed by cleanup. The existing control covers metadata-only function/global references, source contract changes, full IR/BPF ELF equality, and eight lazy/eager cases. Three actual CORE bodies regain two CPU-selection source identities without changing instruction structure; stock admission and separate KVM execution remain pending. This extends compiler metadata retention, not runtime permissions or the allowed callback targets.
