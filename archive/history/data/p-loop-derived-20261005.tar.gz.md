# p-loop-derived-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-derived-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 11,436,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/DERIVED.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/DERIVED.md):

> The remaining six retain other checkpoint preflight exclusions; all ten
> already compile in this diagnostic. This is **zero newly compiled roots**,
> not four admissions. Raw `results/p-loop-derived-20261005/` contains
> `inventory.tsv`, `selected-{before,after}/` and `selected-comparison.json`.

Recorded command/input/tool observations:

- `p-loop-derived-20261005/kvm-final/console.log`: Booting from ROM...Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-derived-20261005/kvm-final/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-loop-derived-20261005/canonical/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/p-section-order/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/p-section-order/work/functions/3570/entry.bc -o /workspaces/repository/.build/p-section-order/work/functions/3570/entry-0.bc

Observed results (source statements, including failed attempts):

- `p-loop-derived-20261005/kvm-final/console.log`: libbpf: prog 'step_entry': BPF program load failed: -ENOSPC
- `p-loop-derived-20261005/kvm-final/console.log`: libbpf: prog 'step_entry': failed to load: -ENOSPC
- `p-loop-derived-20261005/kvm-final/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-derived-20261005/kvm-final/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-loop-derived-20261005/typed-export/11399-codegen.log`: error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x648f74a309e0: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments
- `p-loop-derived-20261005/typed-export/12573-entry.json`: __free_slab.error=native_btf_function_count_0
- `p-loop-derived-20261005/typed-export/6749-codegen.log`: <inline asm>:1:2: error: invalid register/token name

The extract contains 63,794 observation/field/table rows from 2045 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31,440 regular files and read 16,755 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-loop-derived-20261005.tar.gz.001.csv](p-loop-derived-20261005.tar.gz.001.csv), [p-loop-derived-20261005.tar.gz.002.csv](p-loop-derived-20261005.tar.gz.002.csv), [p-loop-derived-20261005.tar.gz.003.csv](p-loop-derived-20261005.tar.gz.003.csv), [p-loop-derived-20261005.tar.gz.004.csv](p-loop-derived-20261005.tar.gz.004.csv), [p-loop-derived-20261005.tar.gz.005.csv](p-loop-derived-20261005.tar.gz.005.csv), [p-loop-derived-20261005.tar.gz.006.csv](p-loop-derived-20261005.tar.gz.006.csv), [p-loop-derived-20261005.tar.gz.007.csv](p-loop-derived-20261005.tar.gz.007.csv), [p-loop-derived-20261005.tar.gz.008.csv](p-loop-derived-20261005.tar.gz.008.csv), [p-loop-derived-20261005.tar.gz.009.csv](p-loop-derived-20261005.tar.gz.009.csv), [p-loop-derived-20261005.tar.gz.010.csv](p-loop-derived-20261005.tar.gz.010.csv), [p-loop-derived-20261005.tar.gz.011.csv](p-loop-derived-20261005.tar.gz.011.csv).
