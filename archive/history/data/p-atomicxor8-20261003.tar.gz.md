# p-atomicxor8-20261003.tar.gz

Recorded 2026-10-10 from `results/p-atomicxor8-20261003.tar.gz`. Run date 2026-10-03 (name); workstream P; stored allocation 149,729,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-999-cohort.md](../../../docs/history/m2-busybox-set-999-cohort.md):

> **One cohort:** 999 exact-joined BusyBox-executed functions, 107,108 traced calls. The 4-vCPU KVM image SHA-256 is `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`; matching linked IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`. Linux 7.1.8 `515e6c58c`, Clang/LLVM 18.1.3. The fixed names and image/IR identities are in canonical-executed.tsv and canonical.json; trace: `results/p-atomicxor8-20261003/trace/trace.txt`. The older 993-function cohort is not comparable.

Recorded command/input/tool observations:

- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/objects/10954.o
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.s
- `p-atomicxor8-20261003/pilot/candidate-shared/work/10954/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-atomicxor8-20261003/pilot/candidate-shared/work/10954/irq.bc -o /workspaces/repository/results/p-atomicxor8-20261003/pilot/candidate-shared/objects/10954.o

Observed results (source statements, including failed attempts):

- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen-asm.log`: error: kernel-src/arch/x86/include/asm/bitops.h:75:3: in function folio_wake_bit void (ptr, i32): unsupported atomic operation, please use 32/64 bit version
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/p-atomicxor8-20261003/pilot/control-shared/work/10954/irq.bc'.
- `p-atomicxor8-20261003/pilot/control-shared/work/10954/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@__wake_up_common'
- `p-atomicxor8-20261003.tar.gz:artifact-counts`: regular_files=11363
- `p-atomicxor8-20261003.tar.gz:artifact-counts`: member_bytes=402815550
- `p-atomicxor8-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=926

The extract contains 101,235 observation/field/table rows from 202 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,363 regular files and read 10,354 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-atomicxor8-20261003.tar.gz.001.csv](p-atomicxor8-20261003.tar.gz.001.csv), [p-atomicxor8-20261003.tar.gz.002.csv](p-atomicxor8-20261003.tar.gz.002.csv), [p-atomicxor8-20261003.tar.gz.003.csv](p-atomicxor8-20261003.tar.gz.003.csv), [p-atomicxor8-20261003.tar.gz.004.csv](p-atomicxor8-20261003.tar.gz.004.csv), [p-atomicxor8-20261003.tar.gz.005.csv](p-atomicxor8-20261003.tar.gz.005.csv), [p-atomicxor8-20261003.tar.gz.006.csv](p-atomicxor8-20261003.tar.gz.006.csv), [p-atomicxor8-20261003.tar.gz.007.csv](p-atomicxor8-20261003.tar.gz.007.csv), [p-atomicxor8-20261003.tar.gz.008.csv](p-atomicxor8-20261003.tar.gz.008.csv), [p-atomicxor8-20261003.tar.gz.009.csv](p-atomicxor8-20261003.tar.gz.009.csv), [p-atomicxor8-20261003.tar.gz.010.csv](p-atomicxor8-20261003.tar.gz.010.csv).
