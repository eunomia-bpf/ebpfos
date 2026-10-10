# m2-busybox-global-data-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-busybox-global-data-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 1,265,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/global-data-probe-round.md](../../../experiments/m2-busybox-set/global-data-probe-round.md):

> The remaining 15 formerly skipped-map cases advance to normal verifier
> checks: nine invalid scalar accesses, five pointer-type failures, and one
> line-info failure. The generated BPF instructions were unchanged; this is a
> target-capability correction in the compiler's load path. Compiler identity
> remains Clang/LLVM 18.1.3; the guest uses libbpf 1.8.0 built from the pinned
> kernel source with the probe correction. Raw coverage, object links, guest
> logs, and inputs: `results/m2-busybox-global-data-20261003/full/`.

Recorded command/input/tool observations:

- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `m2-busybox-global-data-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-global-data-20261003/full/guests/1/qemu-exit-code.txt`: 0
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `m2-busybox-global-data-20261003/full/coverage.tsv`: counts.first_failure.backend_select=1
- `m2-busybox-global-data-20261003/full/coverage.tsv`: counts.first_failure.libbpf_load_failed=1
- `m2-busybox-global-data-20261003/full/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `m2-busybox-global-data-20261003/full/coverage.tsv`: numeric.internal_calls.count=1021
- `m2-busybox-global-data-20261003/full/coverage.tsv`: numeric.donor_calls.count=1021
- `m2-busybox-global-data-20261003/full/coverage.tsv`: numeric.indirect_calls.count=1021

The extract contains 1,030 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-busybox-global-data-20261003/full/guests/0/guest.log: 3657094 bytes of text not read

CSV extracts: [m2-busybox-global-data-20261003.tar.gz.key-001.csv](m2-busybox-global-data-20261003.tar.gz.key-001.csv).
