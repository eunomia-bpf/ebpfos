# r-dual-entry-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-dual-entry-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 21,340,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/dual-entry-metric.md](../../../docs/history/runtime-before-end-state/dual-entry-metric.md):

> Both arms use the same 993-function selection, linked IR, and Linux 7.1.8
> image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
> The compiler is Ubuntu Clang/LLVM 18.1.3. The retry uses the control's
> machine lowering and the generic F entry and prune passes in this commit.
> The 69 objects were loaded in a real KVM guest with four CPUs and 3 GiB RAM.
> Its log ends with all 69 `F_CASE_END` records and `F_GUEST_END`; QEMU exited
> 0. Raw coverage, compiler logs, frozen recipe, selected names, and guest log
> are under `results/r-dual-entry-20261003/invalid-access-69/` and its
> `../driver/` directory. Generated assembly and disposable guest images were
> removed after verification to conserve disk.

Recorded command/input/tool observations:

- `r-dual-entry-20261003/invalid-access-69/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12217/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/12217.o
- `r-dual-entry-20261003/invalid-access-69/work/12741/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12741/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/12741.o
- `r-dual-entry-20261003/invalid-access-69/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/6345/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/6345.o
- `r-dual-entry-20261003/invalid-access-69/work/11533/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/11533/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/11533.o
- `r-dual-entry-20261003/invalid-access-69/work/12290/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12290/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/12290.o
- `r-dual-entry-20261003/invalid-access-69/work/11972/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/11972/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/11972.o
- `r-dual-entry-20261003/invalid-access-69/work/11679/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/11679/callbacks.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/11679.o
- `r-dual-entry-20261003/invalid-access-69/work/13287/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/13287/abi.bc -o /workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/objects/13287.o

Observed results (source statements, including failed attempts):

- `r-dual-entry-20261003/invalid-access-69/work/12217/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-dual-entry-20261003/invalid-access-69/work/12741/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-dual-entry-20261003/invalid-access-69/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-dual-entry-20261003/invalid-access-69/work/11533/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: numeric.internal_calls.count=20800
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: numeric.donor_calls.count=20800
- `r-dual-entry-20261003/invalid-access-69/inventory/functions.tsv`: numeric.indirect_calls.count=20800
- `r-dual-entry-20261003/invalid-access-69/guests/0/qemu-exit-code.txt`: 0
- `r-dual-entry-20261003/invalid-access-69/work/12217/codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/workspaces/repository/results/r-dual-entry-20261003/invalid-access-69/work/12217/abi.bc'.
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.kind.asm=572
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.kind.intrinsic=2
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.kind.module_asm=384
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.call_kind.call=563
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.call_kind.callbr=11
- `r-dual-entry-20261003/pilot3/machine-table.tsv`: counts.call_kind.module=384

The extract contains 27,433 observation/field/table rows from 14 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,275 regular files and read 1,130 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-dual-entry-20261003/invalid-access-69/guests/0/guest.log: 5462086 bytes of text not read
- r-dual-entry-20261003/invalid-access-69/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-dual-entry-20261003/pilot3/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [r-dual-entry-20261003.tar.gz.key-001.csv](r-dual-entry-20261003.tar.gz.key-001.csv), [r-dual-entry-20261003.tar.gz.key-002.csv](r-dual-entry-20261003.tar.gz.key-002.csv), [r-dual-entry-20261003.tar.gz.key-003.csv](r-dual-entry-20261003.tar.gz.key-003.csv).
