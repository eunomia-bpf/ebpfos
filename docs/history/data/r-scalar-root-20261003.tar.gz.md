# r-scalar-root-20261003.tar.gz

Recorded 2026-10-10 from `results/r-scalar-root-20261003.tar.gz`. Run date 2026-10-03 (name); lane R; stored allocation 9,199,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/function-route-result.md](../../../docs/history/runtime-before-end-state/function-route-result.md):

> The target is pure scalar code and this run checks route use and workload
> continuity. It does not compare every returned scalar with native or measure
> a composed BusyBox call share. The latest complete old-image set census remains
> 163/1,021 BPF compiled and 51/1,021 stock-verifier admissions
> (`results/r-scalar-root-20261003/full/coverage.tsv`); this route step changes
> those counts by **+0 compiled, +0 verified**. It changes observed compiled
> calls in this targeted guest from zero to 43.
> The repository `make kvm-test` gate also passed all 10 real-KVM cases with
> this change (`results/kvm-test-20261003T073848Z/`).

Recorded command/input/tool observations:

- `r-scalar-root-20261003/full/work/14351/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-scalar-root-20261003/full/work/14351/abi.bc -o /workspaces/repository/results/r-scalar-root-20261003/full/objects/14351.o
- `r-scalar-root-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-scalar-root-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/r-scalar-root-20261003/full/objects/3551.o
- `r-scalar-root-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-scalar-root-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/r-scalar-root-20261003/full/objects/6345.o

Observed results (source statements, including failed attempts):

- `r-scalar-root-20261003/full/work/14351/codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-scalar-root-20261003/full/work/14351/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-scalar-root-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15375
- `r-scalar-root-20261003/full/whole-forms.tsv`: counts.kind.asm=32451
- `r-scalar-root-20261003/full/whole-forms.tsv`: counts.kind.intrinsic=4603
- `r-scalar-root-20261003/focus/machine-table.tsv`: counts.call_kind.call=563
- `r-scalar-root-20261003/focus/machine-table.tsv`: counts.call_kind.callbr=11
- `r-scalar-root-20261003/focus/machine-table.tsv`: counts.call_kind.module=384

The extract contains 47,686 observation/field/table rows from 138 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,551 regular files and read 5,488 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- r-scalar-root-20261003/full/guests/0/guest.log: 5358760 bytes of text not read
- r-scalar-root-20261003/full/work/11923/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/18204/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/5477/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/14891/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/13977/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-scalar-root-20261003/full/work/13642/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

9 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [r-scalar-root-20261003.tar.gz.001.csv](r-scalar-root-20261003.tar.gz.001.csv), [r-scalar-root-20261003.tar.gz.002.csv](r-scalar-root-20261003.tar.gz.002.csv), [r-scalar-root-20261003.tar.gz.003.csv](r-scalar-root-20261003.tar.gz.003.csv), [r-scalar-root-20261003.tar.gz.004.csv](r-scalar-root-20261003.tar.gz.004.csv), [r-scalar-root-20261003.tar.gz.005.csv](r-scalar-root-20261003.tar.gz.005.csv).
