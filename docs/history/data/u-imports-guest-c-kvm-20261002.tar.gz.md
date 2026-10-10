# u-imports-guest-c-kvm-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-guest-c-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 21,999,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-GUEST-C-FEEDBACK.md](../../../experiments/u-imports/P-GUEST-C-FEEDBACK.md):

> A real four-vCPU KVM guest retried the three emitted ELFs on Linux
> `7.1.8-00193-g72237ebe70b9-dirty`, image SHA-256
> `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
> One has an untyped `.text` entry; two load maps but no recognized program.
> **Zero programs reached stock verifier admission; none executed or took
> over.** Raw: `results/u-imports-guest-c-kvm-20261002/guest.log`.
> The guest image is newer than P's IR snapshot, so layout parity is unproven.
> Arena compat supplies isolation, not verification.

From [experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md](../../../experiments/u-imports/P-TYPED-ENTRY-ADMISSION.md):

> P's 37-object cut leaves three Lane U ELFs after transitive C compile-in.
> The prior guest run loaded no BPF program: `bad_file_open` was an untyped
> `.text` entry, while `debugfs_noop_file_operations` and
> `tracefs_file_operations` were map-only objects. Raw baseline:
> `results/u-imports-guest-c-kvm-20261002/guest.log`.

Recorded command/input/tool observations:

- `u-imports-guest-c-kvm-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-guest-c-kvm-20261002/guest.log`: PROGRAM bad_file_open FAIL fd=-2
- `u-imports-guest-c-kvm-20261002/qemu-exit-code.txt`: 1
- `u-imports-guest-c-kvm-20261002/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-guest-c-kvm-20261002/guest.log`: [    0.029790] Kernel command line: console=ttyS0 init=/init panic=-1
- `u-imports-guest-c-kvm-20261002/guest.log`: LOAD_RESULT -22
- `u-imports-guest-c-kvm-20261002/guest.log`: LOAD_RESULT 0

The extract contains 7 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-guest-c-kvm-20261002.tar.gz.key-001.csv](u-imports-guest-c-kvm-20261002.tar.gz.key-001.csv).
