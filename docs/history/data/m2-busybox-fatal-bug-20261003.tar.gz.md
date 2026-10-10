# m2-busybox-fatal-bug-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-fatal-bug-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 17,653,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/bsr64-round.md](../../../experiments/m2-busybox-set/bsr64-round.md):

> Raw baseline: `results/m2-busybox-fatal-bug-20261003/candidate/`.
> Raw candidate: `results/m2-busybox-bsr64-20261003/candidate/`.

From [experiments/m2-busybox-set/fatal-bug-round.md](../../../experiments/m2-busybox-set/fatal-bug-round.md):

> Raw baseline: `results/m2-busybox-atomic8-20261003/candidate/`.
> Raw candidate: `results/m2-busybox-fatal-bug-20261003/candidate/`.

Recorded command/input/tool observations:

- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-fatal-bug-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-fatal-bug-20261003/candidate/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-fatal-bug-20261003/candidate/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-fatal-bug-20261003/candidate/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-fatal-bug-20261003/candidate/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-fatal-bug-20261003/candidate/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-fatal-bug-20261003/candidate/machine-table.tsv`: counts.call_kind.module=384

The extract contains 50,116 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 191 regular files and read 37 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-fatal-bug-20261003/candidate/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-busybox-fatal-bug-20261003/candidate/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-busybox-fatal-bug-20261003.tar.gz.001.csv](m2-busybox-fatal-bug-20261003.tar.gz.001.csv), [m2-busybox-fatal-bug-20261003.tar.gz.002.csv](m2-busybox-fatal-bug-20261003.tar.gz.002.csv), [m2-busybox-fatal-bug-20261003.tar.gz.003.csv](m2-busybox-fatal-bug-20261003.tar.gz.003.csv), [m2-busybox-fatal-bug-20261003.tar.gz.004.csv](m2-busybox-fatal-bug-20261003.tar.gz.004.csv), [m2-busybox-fatal-bug-20261003.tar.gz.005.csv](m2-busybox-fatal-bug-20261003.tar.gz.005.csv), [m2-busybox-fatal-bug-20261003.tar.gz.006.csv](m2-busybox-fatal-bug-20261003.tar.gz.006.csv).
