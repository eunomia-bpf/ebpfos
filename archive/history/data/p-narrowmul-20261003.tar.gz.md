# p-narrowmul-20261003.tar.gz

Recorded 2026-10-10 from `results/p-narrowmul-20261003.tar.gz`. Run date 2026-10-03 (name); workstream P; stored allocation 68,202,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/BUSYBOX-NARROW-MUL.md](../../archive/experiments/p-planner/BUSYBOX-NARROW-MUL.md):

> The lowered fixture emitted BPF with LLVM 18.1.3. Its host build matched
> the unsigned 128-bit reference in 50,000 edge and random cases, including
> shift boundaries and wide operands. Raw fixture and check output:
> `results/p-narrowmul-20261003/fixture/`.

Recorded command/input/tool observations:

- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/callbacks.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4308.o
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/callbacks.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.s
- `p-narrowmul-20261003/pilot/control-shared/work/4684/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4684/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4684.o

Observed results (source statements, including failed attempts):

- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:37: in function native_sched_clock i64 (): A call to built-in function '__multi3' is not supported.
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:37: in function native_sched_clock i64 (): only small returns supported
- `p-narrowmul-20261003/pilot/run.log`: DONE control-shared compiled= 0 verified= 0
- `p-narrowmul-20261003/pilot/run.log`: DONE candidate-shared compiled= 1 verified= 0
- `p-narrowmul-20261003.tar.gz:artifact-counts`: member_bytes=195286632
- `p-narrowmul-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=495
- `p-narrowmul-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 64,366 observation/field/table rows from 180 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,054 regular files and read 10,547 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-narrowmul-20261003.tar.gz.001.csv](p-narrowmul-20261003.tar.gz.001.csv), [p-narrowmul-20261003.tar.gz.002.csv](p-narrowmul-20261003.tar.gz.002.csv), [p-narrowmul-20261003.tar.gz.003.csv](p-narrowmul-20261003.tar.gz.003.csv), [p-narrowmul-20261003.tar.gz.004.csv](p-narrowmul-20261003.tar.gz.004.csv), [p-narrowmul-20261003.tar.gz.005.csv](p-narrowmul-20261003.tar.gz.005.csv), [p-narrowmul-20261003.tar.gz.006.csv](p-narrowmul-20261003.tar.gz.006.csv), [p-narrowmul-20261003.tar.gz.007.csv](p-narrowmul-20261003.tar.gz.007.csv).
