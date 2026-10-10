# m2-lifter-attribution-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-lifter-attribution-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 7,487,488 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-canonical-round-notes.md](../../../docs/history/m2-busybox-set-canonical-round-notes.md):

> The `c8bd1c71` row combines U `c6daca5b` section conventions and P `c8bd1c71` MC lifting, which landed during the preceding long run. Same-revision two-function KVM control without sections compiled `_raw_read_lock` and `get_fs_type` (2/2; 0 verifier admissions); with sections both stopped at BPF codegen (`results/m2-lifter-attribution-20261003/`, last round's `work/{5056,13456}/`). The section option stays opt-in. Preflight still stops 676 functions before either new pass can act.

Recorded command/input/tool observations:

- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: OPEN_FAIL -2
- `m2-lifter-attribution-20261003/no-sections/coverage.tsv`: counts.first_failure.unresolved_external_btf=2
- `m2-lifter-attribution-20261003/no-sections/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `m2-lifter-attribution-20261003/no-sections/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `m2-lifter-attribution-20261003/no-sections/inventory/functions.tsv`: numeric.indirect_calls.count=20802
- `m2-lifter-attribution-20261003/no-sections/guests/0/qemu-exit-code.txt`: 0
- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-lifter-attribution-20261003/no-sections/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.kind.asm=572
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.kind.module_asm=384
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.call_kind.call=563
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-lifter-attribution-20261003/no-sections/machine-table.tsv`: counts.call_kind.module=384

The extract contains 12,700 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 76 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-lifter-attribution-20261003/no-sections/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-lifter-attribution-20261003/no-sections/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-lifter-attribution-20261003/no-sections/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [m2-lifter-attribution-20261003.tar.gz.key-001.csv](m2-lifter-attribution-20261003.tar.gz.key-001.csv), [m2-lifter-attribution-20261003.tar.gz.key-002.csv](m2-lifter-attribution-20261003.tar.gz.key-002.csv).
