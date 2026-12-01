# r-busybox-entry-root-cohort-20261002.tar.gz

Recorded 2026-10-10 from `results/r-busybox-entry-root-cohort-20261002.tar.gz`. Run date 2026-10-02 (name); workstream R; stored allocation 11,526,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-root-cohort.md](../../../docs/history/runtime-before-end-state/entry-root-cohort.md):

> Raw paired logs, ELFs, hashes, and the 51-row summary:
> `results/r-busybox-entry-root-cohort-20261002/`. Generated guest root files
> and initramfs archives were removed after the guest logs were retained.
> This is an opt-in diagnostic comparison. The full 1,021-function metric
> has not been rerun and remains 101/12; no live component execution or
> takeover is claimed. A map root supplies bounded compat state but not
> Linux object identity or abstract-state equivalence. Arena compat safety
> is isolation, not verification.

Recorded command/input/tool observations:

- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/component-entry-root.LCnHBS/root/abi.bc -o /tmp/component-entry-root.LCnHBS/root.o
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-entry-root-cohort-20261002/14314/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Permission denied
- `r-busybox-entry-root-cohort-20261002/5950.driver.log`: root did not reach expected PASS verdict
- `r-busybox-entry-root-cohort-20261002/14314/qemu-exit-code.txt`: 0
- `r-busybox-entry-root-cohort-20261002.tar.gz:artifact-counts`: regular_files=1728
- `r-busybox-entry-root-cohort-20261002.tar.gz:artifact-counts`: member_bytes=30416955
- `r-busybox-entry-root-cohort-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=104

The extract contains 3,693 observation/field/table rows from 56 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,728 regular files and read 1,518 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-busybox-entry-root-cohort-20261002.tar.gz.001.csv](r-busybox-entry-root-cohort-20261002.tar.gz.001.csv).
