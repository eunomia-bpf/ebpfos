# s-busybox-complete-roots-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-complete-roots-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 252,059,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw final run: `results/s-busybox-complete-roots-20261003/`:

Recorded command/input/tool observations:

- `s-busybox-complete-roots-20261003/control-shared/work/12983/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/work/12983/callbacks.bc -o /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/objects/12983.o
- `s-busybox-complete-roots-20261003/control-shared/work/12217/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/work/12217/abi.bc -o /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/objects/12217.o
- `s-busybox-complete-roots-20261003/control-shared/work/12741/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/work/12741/abi.bc -o /workspaces/repository/results/s-busybox-complete-roots-20261003/control-shared/objects/12741.o

Observed results (source statements, including failed attempts):

- `s-busybox-complete-roots-20261003/newly-admitted.tsv`: counts.control_failure.verifier_invalid_access=3
- `s-busybox-complete-roots-20261003/control-shared/coverage-original-parser.tsv`: counts.first_failure.unmapped_x86_operation=724
- `s-busybox-complete-roots-20261003/newly-admitted.tsv`: counts.candidate_result.pass=3
- `s-busybox-complete-roots-20261003/cli-help.txt`: committed F entry pass revision; defaults to --pass-
- `s-busybox-complete-roots-20261003/cli-help.txt`: --case-timeout CASE_TIMEOUT
- `s-busybox-complete-roots-20261003/cli-help.txt`: --retry-incomplete    on resume, retry cases from a failed guest batch

The extract contains 75,733 observation/field/table rows from 115 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,308 regular files and read 7,791 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-complete-roots-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-complete-roots-20261003/control-shared/guests/0/guest.log: 5737879 bytes of text not read
- s-busybox-complete-roots-20261003/control-shared/guests/1/guest.log: 3962026 bytes of text not read
- s-busybox-complete-roots-20261003/control-shared/guests/2/guest.log: 2804489 bytes of text not read
- s-busybox-complete-roots-20261003/control-shared/work/11949/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-complete-roots-20261003/control-shared/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-complete-roots-20261003/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-complete-roots-20261003/control-shared/work/5477/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

21 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-complete-roots-20261003.tar.gz.001.csv](s-busybox-complete-roots-20261003.tar.gz.001.csv), [s-busybox-complete-roots-20261003.tar.gz.002.csv](s-busybox-complete-roots-20261003.tar.gz.002.csv), [s-busybox-complete-roots-20261003.tar.gz.003.csv](s-busybox-complete-roots-20261003.tar.gz.003.csv), [s-busybox-complete-roots-20261003.tar.gz.004.csv](s-busybox-complete-roots-20261003.tar.gz.004.csv), [s-busybox-complete-roots-20261003.tar.gz.005.csv](s-busybox-complete-roots-20261003.tar.gz.005.csv), [s-busybox-complete-roots-20261003.tar.gz.006.csv](s-busybox-complete-roots-20261003.tar.gz.006.csv), [s-busybox-complete-roots-20261003.tar.gz.007.csv](s-busybox-complete-roots-20261003.tar.gz.007.csv), [s-busybox-complete-roots-20261003.tar.gz.008.csv](s-busybox-complete-roots-20261003.tar.gz.008.csv), [s-busybox-complete-roots-20261003.tar.gz.009.csv](s-busybox-complete-roots-20261003.tar.gz.009.csv), [s-busybox-complete-roots-20261003.tar.gz.010.csv](s-busybox-complete-roots-20261003.tar.gz.010.csv).
