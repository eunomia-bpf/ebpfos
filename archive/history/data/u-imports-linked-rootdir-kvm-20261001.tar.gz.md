# u-imports-linked-rootdir-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-linked-rootdir-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 19,726,336 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/P-LINKED-COMPILE-IN.md](../../archive/experiments/u-imports/P-LINKED-COMPILE-IN.md):

> Raw tables and failures: `results/u-imports-linked-rootdir-37-20261001/`.
> A real four-vCPU KVM guest retried the six ELFs: four stop at missing
> external BTF, one has an untyped `.text` entry, and one loads with no
> recognized program. **Zero programs reached the stock verifier; no
> execution or takeover occurred.** Raw guest log:
> `results/u-imports-linked-rootdir-kvm-20261001/guest.log`. The boot image
> is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
> (Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
> parity was not re-established. Arena compat provides isolation, not
> verification.

Recorded command/input/tool observations:

- `u-imports-linked-rootdir-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00193-g72237ebe70b9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #65 SMP PREEMPT_DYNAMIC Thu Oct  1 23:04:35 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-linked-rootdir-kvm-20261001/guest.log`: OPEN_FAIL -2
- `u-imports-linked-rootdir-kvm-20261001/qemu-exit-code.txt`: 0
- `u-imports-linked-rootdir-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-linked-rootdir-kvm-20261001/guest.log`: [    5.065459] Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000000
- `u-imports-linked-rootdir-kvm-20261001/guest.log`: [    5.066385]  panic+0x4a/0x50

The extract contains 14 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-linked-rootdir-kvm-20261001.tar.gz.key-001.csv](u-imports-linked-rootdir-kvm-20261001.tar.gz.key-001.csv).
