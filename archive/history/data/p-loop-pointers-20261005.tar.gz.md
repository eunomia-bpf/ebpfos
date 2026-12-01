# p-loop-pointers-20261005.tar.gz

Recorded 2026-10-10 from `results/p-loop-pointers-20261005.tar.gz`. Run date 2026-10-05 (name); workstream P; stored allocation 339,968 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/DERIVED.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/DERIVED.md):

> The frozen authority-cut comparison rebuilds all 1,031 roots: **13 to 13
> compiled (+0)**, with 843 extraction, 168 entry and seven codegen failures.
> All 13 emitted objects are byte-identical to the preceding pointer landing.
> Its paired, matching-image stock result **5 to 5 admitted (+0)** is cited
> from `results/p-loop-pointers-20261005/stock/comparison.json`; no new cohort
> stock guest is claimed. Composed execution remains unmeasured. Raw
> `canonical/{build.tsv,summary.json}`, `comparison.json`, `object-comparison.json`.

Recorded command/input/tool observations:

- `p-loop-pointers-20261005/kvm-first/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #9 SMP PREEMPT Mon Oct  5 03:18:44 UTC 2026
- `p-loop-pointers-20261005/kvm-first/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `p-loop-pointers-20261005/stock/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `p-loop-pointers-20261005/kvm-seal-driver.log`: raise RuntimeError(f"direct-slot KVM failed: {out}/console.log")
- `p-loop-pointers-20261005/kvm-seal-driver.log`: RuntimeError: direct-slot KVM failed: /workspaces/repository/results/p-loop-pointers-20261005/kvm/console.log
- `p-loop-pointers-20261005/kvm-first/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-loop-pointers-20261005.tar.gz:artifact-counts`: regular_files=1571
- `p-loop-pointers-20261005.tar.gz:artifact-counts`: member_bytes=1527334
- `p-loop-pointers-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,571 regular files and read 901 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-loop-pointers-20261005/post-lifter-selection.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-loop-pointers-20261005.tar.gz.001.csv](p-loop-pointers-20261005.tar.gz.001.csv).
