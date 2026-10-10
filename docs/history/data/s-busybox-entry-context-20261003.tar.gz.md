# s-busybox-entry-context-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-entry-context-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 174,317,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw evidence is `results/s-busybox-entry-context-20261003/`:

Recorded command/input/tool observations:

- `s-busybox-entry-context-20261003/candidate-full/work/10604/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/work/10604/abi.bc -o /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/objects/10604.o
- `s-busybox-entry-context-20261003/candidate-full/work/10627/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/work/10627/abi.bc -o /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/objects/10627.o
- `s-busybox-entry-context-20261003/candidate-full/work/10754/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/work/10754/abi.bc -o /workspaces/repository/results/s-busybox-entry-context-20261003/candidate-full/objects/10754.o

Observed results (source statements, including failed attempts):

- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: counts.first_failure.unmapped_x86_operation=726
- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: counts.first_failure.unresolved_external_btf=5
- `s-busybox-entry-context-20261003/candidate-full/coverage.tsv`: counts.first_failure.verifier_pointer_type=23
- `s-busybox-entry-context-20261003/driver-help.txt`: --retry-incomplete    on resume, retry cases from a failed guest batch
- `s-busybox-entry-context-20261003/pilot.log`: DONE candidate-pilot compiled= 2 verified= 2
- `s-busybox-entry-context-20261003/regression.log`: PASS: consuming/producing/nested context; balanced, unequal paths, loops and callbacks unchanged; all source bodies preserved

The extract contains 43,809 observation/field/table rows from 228 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,035 regular files and read 7,620 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-entry-context-20261003/candidate-full/guests/0/guest.log: 4258242 bytes of text not read
- s-busybox-entry-context-20261003/candidate-full/guests/1/guest.log: 2083560 bytes of text not read
- s-busybox-entry-context-20261003/candidate-full/work/11938/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-entry-context-20261003/candidate-full/work/13657/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-entry-context-20261003/candidate-full/work/13992/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-entry-context-20261003/candidate-full/work/14906/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-entry-context-20261003/candidate-full/work/18219/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-entry-context-20261003/candidate-full/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

19 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-entry-context-20261003.tar.gz.001.csv](s-busybox-entry-context-20261003.tar.gz.001.csv), [s-busybox-entry-context-20261003.tar.gz.002.csv](s-busybox-entry-context-20261003.tar.gz.002.csv), [s-busybox-entry-context-20261003.tar.gz.003.csv](s-busybox-entry-context-20261003.tar.gz.003.csv), [s-busybox-entry-context-20261003.tar.gz.004.csv](s-busybox-entry-context-20261003.tar.gz.004.csv), [s-busybox-entry-context-20261003.tar.gz.005.csv](s-busybox-entry-context-20261003.tar.gz.005.csv).
