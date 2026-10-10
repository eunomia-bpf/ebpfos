# p-kop-arg-clobber-20261003.tar.gz

Recorded 2026-10-10 from `results/p-kop-arg-clobber-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 58,896,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md](../../../experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md):

> An embedded BPF KOperation call overwrites `r1` through `r5`. The compiler
> previously declared its argument registers as read-only inline-assembly
> inputs, allowing LLVM to keep live values there across the call. The generic
> lowering now ties each argument to an unused output and declares the remaining
> argument registers clobbered. The KOperation encoding, source function bodies,
> and stock verifier are unchanged. In the LLVM 18 backend fixture, the old
> one-argument constraint uses live `r2` after the call; the new constraint
> saves it in `r6` first (`results/p-kop-arg-clobber-20261003/fixture/`).

From [docs/lessons/call-argument-register-clobbers.md](../../../docs/lessons/call-argument-register-clobbers.md):

> On 2026-10-03 b1db47dd tied each KOperation argument to an unused output and declared the remaining argument registers clobbered. The whole register-contract record contrasts an LLVM 18 fixture using live R2 after the old call with corrected code saving that value in R6 first. Raw: `results/p-kop-arg-clobber-20261003/fixture/`. A paired complete 993-root round remained 225 compiled/76 stock-admitted in six real four-vCPU KVM batches, with no gained or lost verdicts. Raw: `results/p-kop-arg-clobber-20261003/full/`. Those loads did not establish execution of the copied Linux bodies or composed replacement.

Recorded command/input/tool observations:

- `p-kop-arg-clobber-20261003/full/control-shared/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/12983/callbacks.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/12983.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/12217/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/12217.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/12741/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/12741/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/12741.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/3551/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/3551.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/6345/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/6345.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/3162/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/3162.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/11533/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/11533/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/11533.o
- `p-kop-arg-clobber-20261003/full/control-shared/work/13210/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/13210/abi.bc -o /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/objects/13210.o

Observed results (source statements, including failed attempts):

- `p-kop-arg-clobber-20261003/full/control-shared/work/12983/codegen-mc.log`: /workspaces/repository/results/p-kop-arg-clobber-20261003/full/control-shared/work/12983/codegen.s:469:2: error: invalid register/token name
- `p-kop-arg-clobber-20261003/full/control-shared/work/12983/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-kop-arg-clobber-20261003/full/control-shared/work/12217/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-kop-arg-clobber-20261003/full/control-shared/work/12741/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-kop-arg-clobber-20261003/full/run.log`: DONE control-shared compiled= 225 verified= 76
- `p-kop-arg-clobber-20261003/full/run.log`: DONE candidate-shared compiled= 225 verified= 76
- `p-kop-arg-clobber-20261003/full/control-shared/guests/0/qemu-exit-code.txt`: 0
- `p-kop-arg-clobber-20261003/full/control-shared/guests/1/qemu-exit-code.txt`: 0
- `p-kop-arg-clobber-20261003/full/control-shared/guests/2/qemu-exit-code.txt`: 0
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.backend_select=2
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.verifier_timeout=1
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `p-kop-arg-clobber-20261003/full/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 112,901 observation/field/table rows from 98 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,596 regular files and read 8,134 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-kop-arg-clobber-20261003/full/control-shared/guests/0/guest.log: 3976542 bytes of text not read
- p-kop-arg-clobber-20261003/full/control-shared/guests/1/guest.log: 4261936 bytes of text not read
- p-kop-arg-clobber-20261003/full/control-shared/guests/2/guest.log: 2583563 bytes of text not read
- p-kop-arg-clobber-20261003/full/control-shared/work/12983/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-arg-clobber-20261003/full/control-shared/work/11363/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-arg-clobber-20261003/full/control-shared/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-arg-clobber-20261003/full/control-shared/work/4466/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-kop-arg-clobber-20261003/full/control-shared/work/6430/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

93 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-kop-arg-clobber-20261003.tar.gz.001.csv](p-kop-arg-clobber-20261003.tar.gz.001.csv), [p-kop-arg-clobber-20261003.tar.gz.002.csv](p-kop-arg-clobber-20261003.tar.gz.002.csv), [p-kop-arg-clobber-20261003.tar.gz.003.csv](p-kop-arg-clobber-20261003.tar.gz.003.csv), [p-kop-arg-clobber-20261003.tar.gz.004.csv](p-kop-arg-clobber-20261003.tar.gz.004.csv), [p-kop-arg-clobber-20261003.tar.gz.005.csv](p-kop-arg-clobber-20261003.tar.gz.005.csv), [p-kop-arg-clobber-20261003.tar.gz.006.csv](p-kop-arg-clobber-20261003.tar.gz.006.csv), [p-kop-arg-clobber-20261003.tar.gz.007.csv](p-kop-arg-clobber-20261003.tar.gz.007.csv), [p-kop-arg-clobber-20261003.tar.gz.008.csv](p-kop-arg-clobber-20261003.tar.gz.008.csv), [p-kop-arg-clobber-20261003.tar.gz.009.csv](p-kop-arg-clobber-20261003.tar.gz.009.csv), [p-kop-arg-clobber-20261003.tar.gz.010.csv](p-kop-arg-clobber-20261003.tar.gz.010.csv), [p-kop-arg-clobber-20261003.tar.gz.011.csv](p-kop-arg-clobber-20261003.tar.gz.011.csv), [p-kop-arg-clobber-20261003.tar.gz.012.csv](p-kop-arg-clobber-20261003.tar.gz.012.csv), [p-kop-arg-clobber-20261003.tar.gz.013.csv](p-kop-arg-clobber-20261003.tar.gz.013.csv), [p-kop-arg-clobber-20261003.tar.gz.014.csv](p-kop-arg-clobber-20261003.tar.gz.014.csv).
