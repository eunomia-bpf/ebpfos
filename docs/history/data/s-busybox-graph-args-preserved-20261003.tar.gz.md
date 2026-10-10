# s-busybox-graph-args-preserved-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-graph-args-preserved-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 352,256 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The earlier positive-offset trial in
> `results/s-busybox-graph-copy-20261003/` appeared to be 219/63 → 219/64.
> The apparent new pass, `irq_fpu_usable`, had byte-identical ELF in both arms
> (SHA-256 `10f92f72643c9b1e32b0aaf6741ef8db5b0a75c06a79fd1ef071b8a7f5cbddf0`).
> Both raw cases have `LOAD_RESULT 0` and the matching zero case status.
> Two boot clocksource messages split the control's `PROGRAM ... PASS fd=6`
> record, causing a false rejection. Rejoining those messages only within the
> program-status span restores the FD record. Corrected counts are
> **219/64 → 219/64 (+0/+0)**, not a compiler gain. Original logs, the original
> parser/coverage and corrected coverage are retained. The selector-only
> 8-function pilot and the preserved-binding 22-function pilot also had no
> admission gain without the signed-offset layout; their evidence is retained
> under `results/s-busybox-graph-arguments-20261003/` and
> `results/s-busybox-graph-args-preserved-20261003/`.

Recorded command/input/tool observations:

- `s-busybox-graph-args-preserved-20261003/candidate-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-graph-args-preserved-20261003/candidate-shared/work/11533/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-graph-args-preserved-20261003/candidate-shared/work/11533/abi.bc -o /workspaces/repository/results/s-busybox-graph-args-preserved-20261003/candidate-shared/objects/11533.o
- `s-busybox-graph-args-preserved-20261003/candidate-shared/work/11547/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-graph-args-preserved-20261003/candidate-shared/work/11547/abi.bc -o /workspaces/repository/results/s-busybox-graph-args-preserved-20261003/candidate-shared/objects/11547.o

Observed results (source statements, including failed attempts):

- `s-busybox-graph-args-preserved-20261003/candidate-shared/coverage-original-parser.tsv`: counts.first_failure.unresolved_external_btf=2
- `s-busybox-graph-args-preserved-20261003/candidate-shared/coverage-original-parser.tsv`: counts.first_failure.unmapped_inline_asm=3
- `s-busybox-graph-args-preserved-20261003/candidate-shared/coverage-original-parser.tsv`: counts.first_failure.verifier_invalid_access=7
- `s-busybox-graph-args-preserved-20261003/control-shared/work/6343/codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@hrtimer_bases_first'
- `s-busybox-graph-args-preserved-20261003/pilot.log`: DONE control-shared compiled= 18 verified= 2
- `s-busybox-graph-args-preserved-20261003/pilot.log`: DONE candidate-shared compiled= 18 verified= 2

The extract contains 2,711 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 662 regular files and read 656 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-graph-args-preserved-20261003/candidate-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-graph-args-preserved-20261003/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-graph-args-preserved-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [s-busybox-graph-args-preserved-20261003.tar.gz.001.csv](s-busybox-graph-args-preserved-20261003.tar.gz.001.csv).
