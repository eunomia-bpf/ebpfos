# u-imports-auto-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-auto-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 7,122,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> Four objects still emit BPF ELF after the ramfs expansion. A real four-vCPU
> KVM guest (Linux `7.1.8-00168-g8d3607b8e544-dirty`, image SHA-256
> `94de0acf10766dd424c260c1ff353965a514fc514f98757d74854bcc47d2d680`)
> tried all four: two stop at
> missing external BTF, one at a missing program type, and one loads an object
> with no recognized program. **Zero programs reached the stock verifier; no
> component ran or took over.** Arena compat would provide isolation, not
> verification. Raw output: `results/u-imports-p-live-20261001/`,
> `results/u-imports-live-providers-20261001/`,
> `results/u-imports-auto-20261001/`,
> `results/u-imports-auto-frontier-20261001/`, and
> `results/u-imports-auto-kvm-20261001/guest.log`.
> The guest image was built after P's Clang IR snapshot; full layout parity
> between them was not re-established in this trial.

Recorded command/input/tool observations:

- `u-imports-auto-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00168-g8d3607b8e544-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #54 SMP PREEMPT_DYNAMIC Thu Oct  1 20:07:54 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-auto-kvm-20261001/guest.log`: OPEN_FAIL -2
- `u-imports-auto-kvm-20261001/qemu-exit-code.txt`: 1
- `u-imports-auto-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-auto-kvm-20261001/guest.log`: LOAD_RESULT 0

The extract contains 23 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 23 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-auto-kvm-20261001.tar.gz.key-001.csv](u-imports-auto-kvm-20261001.tar.gz.key-001.csv).
