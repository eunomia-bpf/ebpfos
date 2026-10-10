# s-busybox-pointer-graph-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-pointer-graph-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 261,623,808 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The initial graph rule ignored constant caller arguments. Its full paired
> run (`results/s-busybox-pointer-graph-20261003/`) was **221/63→221/63**:
> it added `can_vma_merge_left` but lost `check_vma_flags`. A focused rerun of
> the unchanged objects reproduced both outcomes. The latter load returned
> `-EBUSY`, "map is exclusively owned by another BPF program", with zero
> instructions processed; this is the existing L1 map-ownership admission
> gate, not a reported stock instruction-analysis rejection. That gate was
> not changed. The final layout rule uses the entry's actual `gup_flags=0`
> argument and constructs an 80-byte, three-object graph instead of the
> initial ten-object graph using 456 bytes of stack. It preserves that admission.
> This observation does not establish the underlying cause of the initial
> map-ownership failure.

Recorded command/input/tool observations:

- `s-busybox-pointer-graph-20261003/candidate-pilot/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-pointer-graph-20261003/candidate-pilot/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-graph-20261003/candidate-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-pointer-graph-20261003/candidate-shared/objects/12217.o
- `s-busybox-pointer-graph-20261003/candidate-pilot/work/12218/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-graph-20261003/candidate-shared/work/12218/abi.bc -o /workspaces/repository/results/s-busybox-pointer-graph-20261003/candidate-shared/objects/12218.o

Observed results (source statements, including failed attempts):

- `s-busybox-pointer-graph-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.verifier_invalid_access=7
- `s-busybox-pointer-graph-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.verifier_pointer_type=3
- `s-busybox-pointer-graph-20261003/candidate-pilot/coverage.tsv`: counts.first_failure.=1
- `s-busybox-pointer-graph-20261003/full.log`: DONE candidate-shared compiled= 221 verified= 63
- `s-busybox-pointer-graph-20261003/pilot.log`: DONE control-shared compiled= 11 verified= 0
- `s-busybox-pointer-graph-20261003/pilot.log`: DONE candidate-shared compiled= 11 verified= 1

The extract contains 42,284 observation/field/table rows from 116 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,471 regular files and read 7,935 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-pointer-graph-20261003/candidate-shared/guests/0/guest.log: 3442946 bytes of text not read
- s-busybox-pointer-graph-20261003/candidate-shared/guests/1/guest.log: 3893219 bytes of text not read
- s-busybox-pointer-graph-20261003/candidate-shared/guests/2/guest.log: 2780106 bytes of text not read
- s-busybox-pointer-graph-20261003/candidate-shared/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-graph-20261003/candidate-shared/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-graph-20261003/candidate-shared/work/14003/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-graph-20261003/candidate-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-pointer-graph-20261003/candidate-shared/work/18230/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

21 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-pointer-graph-20261003.tar.gz.001.csv](s-busybox-pointer-graph-20261003.tar.gz.001.csv), [s-busybox-pointer-graph-20261003.tar.gz.002.csv](s-busybox-pointer-graph-20261003.tar.gz.002.csv), [s-busybox-pointer-graph-20261003.tar.gz.003.csv](s-busybox-pointer-graph-20261003.tar.gz.003.csv), [s-busybox-pointer-graph-20261003.tar.gz.004.csv](s-busybox-pointer-graph-20261003.tar.gz.004.csv), [s-busybox-pointer-graph-20261003.tar.gz.005.csv](s-busybox-pointer-graph-20261003.tar.gz.005.csv).
