# p-conditional-root-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-conditional-root-20261003.tar.gz`. Run date 2026-10-03 (name); lane P; stored allocation 161,701,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-READY-KOPERATIONS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/net/BUSYBOX-READY-KOPERATIONS.md):

> The matching 993-function set uses image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`
> and Clang/LLVM 18.1.3. The previous complete same-image result was
> 220 BPF objects and 74 stock-verifier admissions:
> `results/p-conditional-root-20261003/full/candidate-shared/coverage.tsv`.

From [experiments/p-planner/BUSYBOX-CONDITIONAL-GRAPHS.md](../../../experiments/p-planner/BUSYBOX-CONDITIONAL-GRAPHS.md):

> Raw coverage, input manifests, compiler logs, objects and complete guest logs:
> `results/p-conditional-root-20261003/full/`. Frozen control and candidate
> source snapshots and their compiler plugins are under
> `.build/p-conditional-root-20261003/`. Generated assembly, linked IR and
> duplicate guest initramfs copies were removed after the run.

Recorded command/input/tool observations:

- `p-conditional-root-20261003/pilot/control-shared/work/12290/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12290/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/12290.o
- `p-conditional-root-20261003/pilot/control-shared/work/12247/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12247/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/12247.o
- `p-conditional-root-20261003/pilot/control-shared/work/14137/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/14137/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/14137.o
- `p-conditional-root-20261003/pilot/control-shared/work/5944/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/5944/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/5944.o
- `p-conditional-root-20261003/pilot/control-shared/work/12223/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12223/callbacks.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/12223.o
- `p-conditional-root-20261003/pilot/control-shared/work/4516/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/4516/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/4516.o
- `p-conditional-root-20261003/pilot/control-shared/work/4487/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/4487/callbacks.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/4487.o
- `p-conditional-root-20261003/pilot/control-shared/work/11524/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/11524/abi.bc -o /workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/objects/11524.o

Observed results (source statements, including failed attempts):

- `p-conditional-root-20261003/pilot/control-shared/work/12290/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-conditional-root-20261003/pilot/control-shared/work/12247/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-conditional-root-20261003/pilot/control-shared/work/14137/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-conditional-root-20261003/pilot/control-shared/work/5944/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `p-conditional-root-20261003/pilot/control-shared/guests/0/qemu-exit-code.txt`: 0
- `p-conditional-root-20261003/pilot/control-shared/work/12290/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12290/abi.bc'.
- `p-conditional-root-20261003/pilot/control-shared/work/12290/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@__get_pfnblock_flags_mask'
- `p-conditional-root-20261003/pilot/control-shared/work/12247/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/p-conditional-root-20261003/pilot/control-shared/work/12247/abi.bc'.
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.builtin_memcpy=1
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.backend_select=1
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `p-conditional-root-20261003/full/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 43,040 observation/field/table rows from 114 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10,446 regular files and read 9,308 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-conditional-root-20261003/pilot/control-shared/guests/0/guest.log: 2044364 bytes of text not read
- p-conditional-root-20261003/pilot/candidate-shared/guests/0/guest.log: 2103892 bytes of text not read
- p-conditional-root-20261003/full/control-shared/guests/0/guest.log: 3896731 bytes of text not read
- p-conditional-root-20261003/full/control-shared/guests/1/guest.log: 4187958 bytes of text not read
- p-conditional-root-20261003/full/control-shared/guests/2/guest.log: 2543082 bytes of text not read
- p-conditional-root-20261003/full/control-shared/work/12983/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-conditional-root-20261003/full/control-shared/work/11363/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-conditional-root-20261003/full/control-shared/work/13286/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

106 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [p-conditional-root-20261003.tar.gz.key-001.csv](p-conditional-root-20261003.tar.gz.key-001.csv), [p-conditional-root-20261003.tar.gz.key-002.csv](p-conditional-root-20261003.tar.gz.key-002.csv), [p-conditional-root-20261003.tar.gz.key-003.csv](p-conditional-root-20261003.tar.gz.key-003.csv), [p-conditional-root-20261003.tar.gz.key-004.csv](p-conditional-root-20261003.tar.gz.key-004.csv), [p-conditional-root-20261003.tar.gz.key-005.csv](p-conditional-root-20261003.tar.gz.key-005.csv).
