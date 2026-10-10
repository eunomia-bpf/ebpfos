# s-busybox-constant-gep-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-constant-gep-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 424,083,456 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The latest M2 selected set, `results/m2-root-layout-20261003/merged/`, was
> **254 compiled / 97 admitted** on the same image and linked IR. Both fd
> functions were compiled and rejected there. Adding only newly admitted
> candidate rows to that selected set yields **254 compiled / 99 admitted
> (+0/+2)**. The complete selected table, reused object links, prior table and
> counts are in `results/s-busybox-constant-gep-20261003/selected/`. This combines
> individually verified objects from multiple generic compiler configurations;
> the combined 254-object set has not been batch reloaded or run composed.
> The paired 235-object pipeline is an isolated control for the rule, not a
> replacement for M2's broader pipeline. Relative to S's prior 237/88 pair,
> both arms share three codegen losses (`___task_rq_lock`, `_raw_read_lock`,
> `get_fs_type`) and one gain (`uprobe_munmap`), outside the paired effect. All 88 earlier admissions remain in this final pair.

Recorded command/input/tool observations:

- `s-busybox-constant-gep-20261003/pilot/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-constant-gep-20261003/pilot/control-shared/work/4516/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-constant-gep-20261003/pilot/control-shared/work/4516/optimized.bc -o /workspaces/repository/results/s-busybox-constant-gep-20261003/pilot/control-shared/objects/4516.o
- `s-busybox-constant-gep-20261003/pilot/control-shared/work/13424/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-constant-gep-20261003/pilot/control-shared/work/13424/optimized.bc -o /workspaces/repository/results/s-busybox-constant-gep-20261003/pilot/control-shared/objects/13424.o

Observed results (source statements, including failed attempts):

- `s-busybox-constant-gep-20261003/selected/prior-coverage.tsv`: counts.first_failure.unmapped_x86_operation=714
- `s-busybox-constant-gep-20261003/selected/prior-coverage.tsv`: counts.first_failure.unresolved_external_btf=74
- `s-busybox-constant-gep-20261003/selected/prior-coverage.tsv`: counts.first_failure.verifier_pointer_type=35
- `s-busybox-constant-gep-20261003/final/candidate-shared/coverage.tsv`: numeric.internal_calls.count=993
- `s-busybox-constant-gep-20261003/final/candidate-shared/coverage.tsv`: numeric.donor_calls.count=993
- `s-busybox-constant-gep-20261003/final/candidate-shared/coverage.tsv`: numeric.indirect_calls.count=993

The extract contains 162,027 observation/field/table rows from 347 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30,119 regular files and read 28,965 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-constant-gep-20261003/pilot/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-constant-gep-20261003/address-diagnostic/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-constant-gep-20261003/driver-smoke/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-constant-gep-20261003/full/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-constant-gep-20261003/full/control-shared/guests/0/guest.log: 4116219 bytes of text not read
- s-busybox-constant-gep-20261003/full/control-shared/guests/1/guest.log: 4078326 bytes of text not read
- s-busybox-constant-gep-20261003/full/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-constant-gep-20261003/full/control-shared/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

35 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-constant-gep-20261003.tar.gz.001.csv](s-busybox-constant-gep-20261003.tar.gz.001.csv), [s-busybox-constant-gep-20261003.tar.gz.002.csv](s-busybox-constant-gep-20261003.tar.gz.002.csv), [s-busybox-constant-gep-20261003.tar.gz.003.csv](s-busybox-constant-gep-20261003.tar.gz.003.csv), [s-busybox-constant-gep-20261003.tar.gz.004.csv](s-busybox-constant-gep-20261003.tar.gz.004.csv), [s-busybox-constant-gep-20261003.tar.gz.005.csv](s-busybox-constant-gep-20261003.tar.gz.005.csv), [s-busybox-constant-gep-20261003.tar.gz.006.csv](s-busybox-constant-gep-20261003.tar.gz.006.csv), [s-busybox-constant-gep-20261003.tar.gz.007.csv](s-busybox-constant-gep-20261003.tar.gz.007.csv), [s-busybox-constant-gep-20261003.tar.gz.008.csv](s-busybox-constant-gep-20261003.tar.gz.008.csv), [s-busybox-constant-gep-20261003.tar.gz.009.csv](s-busybox-constant-gep-20261003.tar.gz.009.csv), [s-busybox-constant-gep-20261003.tar.gz.010.csv](s-busybox-constant-gep-20261003.tar.gz.010.csv), [s-busybox-constant-gep-20261003.tar.gz.011.csv](s-busybox-constant-gep-20261003.tar.gz.011.csv), [s-busybox-constant-gep-20261003.tar.gz.012.csv](s-busybox-constant-gep-20261003.tar.gz.012.csv), [s-busybox-constant-gep-20261003.tar.gz.013.csv](s-busybox-constant-gep-20261003.tar.gz.013.csv), [s-busybox-constant-gep-20261003.tar.gz.014.csv](s-busybox-constant-gep-20261003.tar.gz.014.csv), [s-busybox-constant-gep-20261003.tar.gz.015.csv](s-busybox-constant-gep-20261003.tar.gz.015.csv), [s-busybox-constant-gep-20261003.tar.gz.016.csv](s-busybox-constant-gep-20261003.tar.gz.016.csv), [s-busybox-constant-gep-20261003.tar.gz.017.csv](s-busybox-constant-gep-20261003.tar.gz.017.csv), [s-busybox-constant-gep-20261003.tar.gz.018.csv](s-busybox-constant-gep-20261003.tar.gz.018.csv), [s-busybox-constant-gep-20261003.tar.gz.019.csv](s-busybox-constant-gep-20261003.tar.gz.019.csv), [s-busybox-constant-gep-20261003.tar.gz.020.csv](s-busybox-constant-gep-20261003.tar.gz.020.csv).
