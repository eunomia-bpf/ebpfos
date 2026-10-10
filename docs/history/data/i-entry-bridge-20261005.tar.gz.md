# i-entry-bridge-20261005.tar.gz

Recorded 2026-10-10 from `results/i-entry-bridge-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 4,104,192 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/slot/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/i-indirect/slot/README.md):

> Completed evidence: `results/i-entry-bridge-20261005/slot-kvm/console.log`:
> **1 compiled / 1 admitted / 1 composed / 1 exercised**, 12,000 comparisons,
> zero mismatches, 44 ordinary compiled calls and zero native fallbacks in the
> BusyBox window. Closed-gate native fallback passes. Linux 7.1.8, Clang/LLVM
> 18.1.3, four real KVM vCPUs, image SHA
> `06fdb42e36949068727ffacd05427982b879a6450234d8770c07148db9c95713`.
> The verifier processes 3,289 instructions at its stock 1,000,000 limit.
> Its source is byte-identical to S's snapshot, and the Linux PELT source is
> byte-identical to the pinned kernel source. Config, compiler/program/source
> identities, disassembly, image and raw failures are retained with the run.

Recorded command/input/tool observations:

- `i-entry-bridge-20261005/slot-kvm/failed-map-info-console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #44 SMP PREEMPT Mon Oct  5 04:50:15 UTC 2026
- `i-entry-bridge-20261005/slot-kvm/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #45 SMP PREEMPT Mon Oct  5 04:59:14 UTC 2026
- `i-entry-bridge-20261005/slot-kvm/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `i-entry-bridge-20261005/scalar-slot-metadata-attempt/outcomes.tsv`: counts.first_failure_stage.slot=896
- `i-entry-bridge-20261005/scalar-slot-metadata-attempt/outcomes.tsv`: counts.first_failure_stage.entry=42
- `i-entry-bridge-20261005/scalar-slot-metadata-attempt/12570-entry.json`: free_to_partial_list.error=native_argument_count
- `i-entry-bridge-20261005/scalar-slot-metadata-attempt/3193-entry.json`: __dequeue_signal.error=native_parameter_type
- `i-entry-bridge-20261005/scalar-slot-metadata-attempt/12042-entry.json`: vm_stat_account.arguments[0]=ptr
- `i-entry-bridge-20261005.tar.gz:artifact-counts`: regular_files=16431
- `i-entry-bridge-20261005.tar.gz:artifact-counts`: member_bytes=7995390
- `i-entry-bridge-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16,431 regular files and read 3,147 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- i-entry-bridge-20261005/slot-cohort.jsonl: oversized observation omitted

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-entry-bridge-20261005.tar.gz.001.csv](i-entry-bridge-20261005.tar.gz.001.csv), [i-entry-bridge-20261005.tar.gz.002.csv](i-entry-bridge-20261005.tar.gz.002.csv), [i-entry-bridge-20261005.tar.gz.003.csv](i-entry-bridge-20261005.tar.gz.003.csv), [i-entry-bridge-20261005.tar.gz.004.csv](i-entry-bridge-20261005.tar.gz.004.csv), [i-entry-bridge-20261005.tar.gz.005.csv](i-entry-bridge-20261005.tar.gz.005.csv), [i-entry-bridge-20261005.tar.gz.006.csv](i-entry-bridge-20261005.tar.gz.006.csv).
