# p-narrowmul-20261003.tar.gz

Recorded 2026-10-10 from `results/p-narrowmul-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 68,202,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/BUSYBOX-NARROW-MUL.md](../../../experiments/p-planner/BUSYBOX-NARROW-MUL.md):

> The lowered fixture emitted BPF with LLVM 18.1.3. Its host build matched
> the unsigned 128-bit reference in 50,000 edge and random cases, including
> shift boundaries and wide operands. Raw fixture and check output:
> `results/p-narrowmul-20261003/fixture/`.

Recorded command/input/tool observations:

- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/callbacks.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4308.o
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/callbacks.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.s
- `p-narrowmul-20261003/pilot/control-shared/work/4684/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4684/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4684.o
- `p-narrowmul-20261003/pilot/control-shared/work/4684/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4684/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4684/codegen.s
- `p-narrowmul-20261003/pilot/control-shared/work/4382/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4382/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4382.o
- `p-narrowmul-20261003/pilot/control-shared/work/4382/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4382/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4382/codegen.s
- `p-narrowmul-20261003/pilot/control-shared/work/4309/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4309/callbacks.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4309.o
- `p-narrowmul-20261003/pilot/control-shared/work/4303/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/work/4303/irq.bc -o /workspaces/repository/results/p-narrowmul-20261003/pilot/control-shared/objects/4303.o

Observed results (source statements, including failed attempts):

- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:37: in function native_sched_clock i64 (): A call to built-in function '__multi3' is not supported.
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:37: in function native_sched_clock i64 (): only small returns supported
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:44: in function native_sched_clock i64 (): A call to built-in function '__lshrti3' is not supported.
- `p-narrowmul-20261003/pilot/control-shared/work/4308/codegen.log`: error: /workspaces/repository/kernel/include/linux/math64.h:177:44: in function native_sched_clock i64 (): only small returns supported
- `p-narrowmul-20261003/pilot/run.log`: DONE control-shared compiled= 0 verified= 0
- `p-narrowmul-20261003/pilot/run.log`: DONE candidate-shared compiled= 1 verified= 0
- `p-narrowmul-20261003/full/p-table.tsv`: counts.kind.asm=572
- `p-narrowmul-20261003/full/p-table.tsv`: counts.kind.intrinsic=2
- `p-narrowmul-20261003/full/p-table.tsv`: counts.kind.module_asm=384
- `p-narrowmul-20261003/full/p-table.tsv`: counts.call_kind.call=563
- `p-narrowmul-20261003/full/p-table.tsv`: counts.call_kind.callbr=11
- `p-narrowmul-20261003/full/p-table.tsv`: counts.call_kind.module=384

The extract contains 200,631 observation/field/table rows from 179 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 11,054 regular files and read 10,546 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-narrowmul-20261003/pilot/control-shared/work/4308/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/control-shared/work/4684/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/control-shared/work/4382/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/control-shared/work/4309/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/control-shared/work/4303/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/candidate-shared/work/4308/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/candidate-shared/work/4684/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-narrowmul-20261003/pilot/candidate-shared/work/4382/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

167 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-narrowmul-20261003.tar.gz.001.csv](p-narrowmul-20261003.tar.gz.001.csv), [p-narrowmul-20261003.tar.gz.002.csv](p-narrowmul-20261003.tar.gz.002.csv), [p-narrowmul-20261003.tar.gz.003.csv](p-narrowmul-20261003.tar.gz.003.csv), [p-narrowmul-20261003.tar.gz.004.csv](p-narrowmul-20261003.tar.gz.004.csv), [p-narrowmul-20261003.tar.gz.005.csv](p-narrowmul-20261003.tar.gz.005.csv), [p-narrowmul-20261003.tar.gz.006.csv](p-narrowmul-20261003.tar.gz.006.csv), [p-narrowmul-20261003.tar.gz.007.csv](p-narrowmul-20261003.tar.gz.007.csv), [p-narrowmul-20261003.tar.gz.008.csv](p-narrowmul-20261003.tar.gz.008.csv), [p-narrowmul-20261003.tar.gz.009.csv](p-narrowmul-20261003.tar.gz.009.csv), [p-narrowmul-20261003.tar.gz.010.csv](p-narrowmul-20261003.tar.gz.010.csv), [p-narrowmul-20261003.tar.gz.011.csv](p-narrowmul-20261003.tar.gz.011.csv), [p-narrowmul-20261003.tar.gz.012.csv](p-narrowmul-20261003.tar.gz.012.csv), [p-narrowmul-20261003.tar.gz.013.csv](p-narrowmul-20261003.tar.gz.013.csv), [p-narrowmul-20261003.tar.gz.014.csv](p-narrowmul-20261003.tar.gz.014.csv), [p-narrowmul-20261003.tar.gz.015.csv](p-narrowmul-20261003.tar.gz.015.csv), [p-narrowmul-20261003.tar.gz.016.csv](p-narrowmul-20261003.tar.gz.016.csv), [p-narrowmul-20261003.tar.gz.017.csv](p-narrowmul-20261003.tar.gz.017.csv), [p-narrowmul-20261003.tar.gz.018.csv](p-narrowmul-20261003.tar.gz.018.csv), [p-narrowmul-20261003.tar.gz.019.csv](p-narrowmul-20261003.tar.gz.019.csv), [p-narrowmul-20261003.tar.gz.020.csv](p-narrowmul-20261003.tar.gz.020.csv), [p-narrowmul-20261003.tar.gz.021.csv](p-narrowmul-20261003.tar.gz.021.csv), [p-narrowmul-20261003.tar.gz.022.csv](p-narrowmul-20261003.tar.gz.022.csv), [p-narrowmul-20261003.tar.gz.023.csv](p-narrowmul-20261003.tar.gz.023.csv).
