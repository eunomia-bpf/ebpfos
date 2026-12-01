# Separate function extractions duplicated shared source state

Independently extracting two functions with their globals can produce two definitions of the same source object. Linking those fragments then fails before the intended compiler control, while merging arbitrary equal initializers would risk changing Linux object identity.

## What happened

On 2026-10-10 [f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e) retained a per-CPU retirement host control whose separately extracted functions duplicated `__per_cpu_offset`. Linking reported `symbol multiply defined!`. Selecting `arch_asym_cpu_priority` and `sched_set_itmt_core_prio` together from one source module retained one definition; the corrected host control checked unchanged CPU arguments and selections.

Failed and corrected commands are in `results/u-percpu-retirement-20261010.tar.gz`; [the frozen U report](https://github.com/eunomia-bpf/ebpfos/blob/f187c14e/archive/experiments/u-imports/STATUS.md) records seven host controls/1,436 checks and builds of both compiler consumers for the overall retirement step. Those totals do not establish stock admission, per-CPU section-base production or execution of these extracted functions. This workstream did not rerun the control.

The same extraction problem had appeared on 2026-10-02. [41c4a403](https://github.com/eunomia-bpf/ebpfos/commit/41c4a403) and [the recursive file-method record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/recursive-file-closure.md) retain independent per-method probes but lower the union of final package callbacks once and link one extracted source module. This avoids duplicate shared definitions without treating equal writable initializers as interchangeable objects. Previously reported unresolved `seq_read_iter`, `init_sync_kiocb` and `traverse` were also definitions omitted from extraction; including them exposed the actual allocation, locking and iterator imports. `port_debugfs_fops` still had no verifier or execution result. The `mem.c` package separately passed its bounded stock-load and live-device tests on the coherent `f22125085` image, after an older image failed before provider load. Raw: `results/m3-recursive-file-20261002/char-f221-kvm/guest.log`. This historical package success supplies no current all-eBPF closure credit.

The October14 [PTE policy selection/CSV](../experiments/proto/archive/loops/mprotect-policy-loop-selection/analysis.md) reaches the same duplicate-definition failure at native diagnostic linking. Explicit canonical selection now retains the real `vmemmap_base` definition, while the reused controller also defines it; `results/proto-mprotect-policy-20261014-01/` stops before KVM with multiple definitions. Making the controller declaration-only retains one actual source object, whose private fixture value is set before the original call. Final `-02/` separately executes2,806 native cases and5,612 compiled comparisons with matching results/read histories. This fixes diagnostic ownership of a definition, not live kernel global authority or source sharing between components.

## Root cause

Two independent extractions each carried the same definition before linking. The observed error is duplicate source storage, distinct from omitting a definition or LLVM assigning separate identities to equivalent unit types.

## Options and trade-offs

Selecting both roots together is a small diagnostic repair that preserves one source definition. Keeping duplicate writable objects changes sharing; blindly coalescing equal initializers can merge objects Linux intended to keep separate. A general linker must retain source ownership/linkage and map references to the intended definition, at additional compiler effort. None of these host choices grants verifier pointer authority or improves measured runtime cost. They fit [Design P2/P4 Compilation and in-place data](../../docs/design.md); per-CPU representation remains unchanged.

## Decision and rule location

The recorded control selects both canonical functions in one extraction. [Design Compilation](../../docs/design.md) owns source units and data identity; [CONTRIBUTING.md](../../CONTRIBUTING.md) distinguishes host diagnostics from execution. The [per-CPU idiom](../history/idioms/per-cpu-pointers.md) retains the unresolved stock producer obligation.

## Notice it early

Inspect definitions in every extracted fragment before linking and distinguish a missing symbol from a multiply defined symbol. Select related diagnostic roots together when they intentionally share one source global.

## Related lessons

[Missing extracted definition](extracted-global-definition.md), [private storage identity](compiler-private-storage-identity.md), [separate LLVM unit types](llvm-unit-type-identity.md), [per-CPU instance arrays](percpu-instance-arrays.md).

The [constant-pointer ABI checks/CSVs](../../experiments/v-verifier/CONSTANT-POINTER-ABI-20261011.md)
repeat this trap with `alternative_instructions` and
`alternatives_smp_module_add`: separate fragments duplicate
`uniproc_patched`. The final baseline/candidate comparison extracts both
source bodies together through the component linker, retaining one source
object. It compiles only the two touched callers; this host check is not a
whole-image admission measurement.

The [October16 literal-format family/CSVs](../experiments/p-asm-files/native-literal-words-20261016/analysis.md)
repeats this with `.str`: separate normal/wide caller extractions fail with
`symbol multiply defined!`. Extracting all three family entry roots together
retains one source global. The corrected native C/native-entry KVM comparison
matches12,288 complete return/store pairs. This diagnostic repair supplies no
scheduler admission or source-storage authority. Raw failed and corrected
commands remain in `results/p-native-literal-words-20261016/` until publication.


The October16 [retained-code family/CSVs](../experiments/p-asm-files/native-retained-init-20261016/analysis.md) repeats the host duplicate-definition trap: `llvm-extract --glob=state` makes the selected internal global externally visible in each independent oracle object. Linking both reports multiple definition of `state` before execution. Explicitly renaming the retained oracle’s state and live callee keeps the two intended independent states; no product source globals are merged or renamed. The corrected20-control family matches16,384 complete return/store pairs in KVM. The original linker refusal is preserved in `results/p-retained-init-code-20261016/third-family-commands.jsonl.gz`.
