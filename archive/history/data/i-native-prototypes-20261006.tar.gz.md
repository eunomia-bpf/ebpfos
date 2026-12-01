# i-native-prototypes-20261006.tar.gz

Recorded 2026-10-10 from `results/i-native-prototypes-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 9,572,352 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw current/baseline compiler snapshots, direct IR/BTF inspectors and output,
> regression controls, exact diagnostic object hashes/objects, commands and
> stock guest console are hash-verified in
> `results/i-native-prototypes-20261006.tar.gz` (**77 hash-verified files /
> 9,569,166 compressed bytes**). Large replay IR and completed guest files are removed from the single reused active variant. The full
> matching 992-source build/load/composition remains M2/R's ongoing round;
> no full-cohort extrapolation is made from these ten cases.

Recorded command/input/tool observations:

- `i-native-prototypes-20261006/kvm/guest-wire.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026
- `i-native-prototypes-20261006/kvm/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Tue Oct  6 09:59:31 UTC 2026

Observed results (source statements, including failed attempts):

- `i-native-prototypes-20261006/9.log`: indirect_target	call_timer_fn.step	hw_failure_emergency_action_func	native_import
- `i-native-prototypes-20261006/9.log`: indirect_target	__SCT__amd_pmu_branch_add	hw_failure_emergency_action_func	native_import
- `i-native-prototypes-20261006/9.log`: indirect_target	call_timer_fn.step	error	native_import
- `i-native-prototypes-20261006/9.log`: indirect_target	__SCT__amd_pmu_branch_add	error	native_import
- `i-native-prototypes-20261006.tar.gz:artifact-counts`: member_bytes=36586161
- `i-native-prototypes-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3
- `i-native-prototypes-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=10

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 78 regular files and read 44 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-native-prototypes-20261006/current-candidate-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-native-prototypes-20261006.tar.gz.001.csv](i-native-prototypes-20261006.tar.gz.001.csv).
