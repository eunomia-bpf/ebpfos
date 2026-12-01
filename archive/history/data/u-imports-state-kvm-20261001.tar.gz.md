# u-imports-state-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-state-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 7,393,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The five emitted objects were retried in a real four-vCPU KVM guest at
> `results/u-imports-state-kvm-20261001/guest.log` (Linux
> `7.1.8-00178-gdbabc2008c7d-dirty`, image SHA-256
> `4b0b1d9b058fac9af2d80e864feac0ce2fd8bfdeeb1a976dc666c11dbb3b641a`).
> Three stop at missing external BTF, one at an untyped `.text` entry, and
> one loads an object with no recognized program. **Zero programs reached
> the stock verifier or executed.** This image is newer than P's IR build;
> layout parity with that build was not established. Arena compat provides
> isolation, not verification.

Recorded command/input/tool observations:

- `u-imports-state-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00178-gdbabc2008c7d-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #59 SMP PREEMPT_DYNAMIC Thu Oct  1 21:16:50 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-state-kvm-20261001/guest.log`: OPEN_FAIL -2
- `u-imports-state-kvm-20261001/qemu-exit-code.txt`: 1
- `u-imports-state-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1

The extract contains 27 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-state-kvm-20261001.tar.gz.key-001.csv](u-imports-state-kvm-20261001.tar.gz.key-001.csv).
