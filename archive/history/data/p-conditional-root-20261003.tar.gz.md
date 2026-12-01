# p-conditional-root-20261003.tar.gz

Recorded 2026-10-10 from `results/p-conditional-root-20261003.tar.gz`. Run date 2026-10-03 (name); workstream P; stored allocation 161,701,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-READY-KOPERATIONS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-READY-KOPERATIONS.md):

> The matching 993-function set uses image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`
> and Clang/LLVM 18.1.3. The previous complete same-image result was
> 220 BPF objects and 74 stock-verifier admissions:
> `results/p-conditional-root-20261003/full/candidate-shared/coverage.tsv`.

Recorded command/input/tool observations:

- `p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `p-conditional-root-20261003/pilot/control-shared/work/12290/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12290/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/12290.o
- `p-conditional-root-20261003/pilot/control-shared/work/12247/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12247/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/12247.o

Observed results (source statements, including failed attempts):

- `p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log`: libbpf: object '2936__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `p-conditional-root-20261003/pilot/control-shared/guests/0/qemu-exit-code.txt`: 0
- `p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-conditional-root-20261003.tar.gz:artifact-counts`: regular_files=10446
- `p-conditional-root-20261003.tar.gz:artifact-counts`: member_bytes=429607560
- `p-conditional-root-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1032

The extract contains 51,361 observation/field/table rows from 115 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10,446 regular files and read 9,309 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-conditional-root-20261003.tar.gz.001.csv](p-conditional-root-20261003.tar.gz.001.csv), [p-conditional-root-20261003.tar.gz.002.csv](p-conditional-root-20261003.tar.gz.002.csv), [p-conditional-root-20261003.tar.gz.003.csv](p-conditional-root-20261003.tar.gz.003.csv), [p-conditional-root-20261003.tar.gz.004.csv](p-conditional-root-20261003.tar.gz.004.csv), [p-conditional-root-20261003.tar.gz.005.csv](p-conditional-root-20261003.tar.gz.005.csv), [p-conditional-root-20261003.tar.gz.006.csv](p-conditional-root-20261003.tar.gz.006.csv), [p-conditional-root-20261003.tar.gz.007.csv](p-conditional-root-20261003.tar.gz.007.csv).
