# s-busybox-loop-indices-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-loop-indices-20261003.tar.gz`. Run date 2026-10-03 (name); lane S; stored allocation 124,813,312 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Raw coverage, objects, frozen sources, recipes and complete KVM serial logs
> are in `results/s-busybox-loop-indices-20261003/full/`, including
> `paired-counts.json`, `newly-admitted.tsv`, `parser-repair.txt`,
> `coverage-original-parser.tsv` in each arm, and replay `paired-shared.py`.
> The six real four-vCPU guests load 100/100/37 objects per arm. All reach
> `F_GUEST_END`, report four CPUs and QEMU exit 0. One guest reports the RCU
> stall above. After the census the minimal image reports unsupported final
> `ioperm` and an init panic; the harness returns 1 because it expects another
> debug-exit code. These are completed loader runs, not successful guest
> shutdown or execution of the source bodies.

Recorded command/input/tool observations:

- `s-busybox-loop-indices-20261003/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-loop-indices-20261003/control-shared/work/4516/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-loop-indices-20261003/control-shared/work/4516/optimized.bc -o /workspaces/repository/results/s-busybox-loop-indices-20261003/control-shared/objects/4516.o
- `s-busybox-loop-indices-20261003/control-shared/work/4472/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-loop-indices-20261003/control-shared/work/4472/optimized.bc -o /workspaces/repository/results/s-busybox-loop-indices-20261003/control-shared/objects/4472.o

Observed results (source statements, including failed attempts):

- `s-busybox-loop-indices-20261003/control-shared/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `s-busybox-loop-indices-20261003/control-shared/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `s-busybox-loop-indices-20261003/control-shared/guests/0/qemu-exit-code.txt`: 0
- `s-busybox-loop-indices-20261003/host-regressions.log`: PASS: constant pointer selects across direct calls, distinct roots and negative offsets; unknown/map conditions and oversized graphs retain the map root; source bodies unchanged
- `s-busybox-loop-indices-20261003/host-regressions.log`: PASS: scalar callees use checked map roots; source bodies unchanged; nullable, oversized, dynamic, recursive and empty layouts stay unbound
- `s-busybox-loop-indices-20261003/host-regressions.log`: PASS: padding removed from bounded private mirrors; map scalars stay unknown; returned aliases, dense accesses, external targets and oversized extents keep fallback

The extract contains 74,931 observation/field/table rows from 87 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 9,560 regular files and read 9,230 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- s-busybox-loop-indices-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-loop-indices-20261003/full/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-loop-indices-20261003/full/control-shared/guests/0/guest.log: 3986823 bytes of text not read
- s-busybox-loop-indices-20261003/full/control-shared/guests/1/guest.log: 4089117 bytes of text not read
- s-busybox-loop-indices-20261003/full/control-shared/work/14917/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-loop-indices-20261003/full/control-shared/work/13668/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- s-busybox-loop-indices-20261003/full/candidate-shared/guests/0/guest.log: 4072248 bytes of text not read
- s-busybox-loop-indices-20261003/full/candidate-shared/guests/1/guest.log: 4090703 bytes of text not read

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [s-busybox-loop-indices-20261003.tar.gz.001.csv](s-busybox-loop-indices-20261003.tar.gz.001.csv), [s-busybox-loop-indices-20261003.tar.gz.002.csv](s-busybox-loop-indices-20261003.tar.gz.002.csv), [s-busybox-loop-indices-20261003.tar.gz.003.csv](s-busybox-loop-indices-20261003.tar.gz.003.csv), [s-busybox-loop-indices-20261003.tar.gz.004.csv](s-busybox-loop-indices-20261003.tar.gz.004.csv), [s-busybox-loop-indices-20261003.tar.gz.005.csv](s-busybox-loop-indices-20261003.tar.gz.005.csv), [s-busybox-loop-indices-20261003.tar.gz.006.csv](s-busybox-loop-indices-20261003.tar.gz.006.csv), [s-busybox-loop-indices-20261003.tar.gz.007.csv](s-busybox-loop-indices-20261003.tar.gz.007.csv), [s-busybox-loop-indices-20261003.tar.gz.008.csv](s-busybox-loop-indices-20261003.tar.gz.008.csv), [s-busybox-loop-indices-20261003.tar.gz.009.csv](s-busybox-loop-indices-20261003.tar.gz.009.csv), [s-busybox-loop-indices-20261003.tar.gz.010.csv](s-busybox-loop-indices-20261003.tar.gz.010.csv).
