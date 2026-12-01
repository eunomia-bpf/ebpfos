# u-imports-ref-filter-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-ref-filter-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 8,843,264 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/README.md](../../../docs/history/toolchain-before-end-state/u-imports-native/README.md):

> `results/u-imports-ref-filter-kvm-20261001/guest.log` is the four-vCPU stock
> verifier check of the generated reference wrappers. A balanced `fget`/`fput`
> program loaded; a program that omitted `fput` failed with `Unreleased
> reference id=2`. Neither probe was attached or executed.

Recorded command/input/tool observations:

- `u-imports-ref-filter-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00159-gd9e388f0a9d9-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #46 SMP PREEMPT_DYNAMIC Thu Oct  1 13:29:08 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-ref-filter-kvm-20261001/guest.log`: PROGRAM u_ref_probe FAIL fd=-2
- `u-imports-ref-filter-kvm-20261001/qemu-exit-code.txt`: 1
- `u-imports-ref-filter-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-ref-filter-kvm-20261001/guest.log`: processed 9 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `u-imports-ref-filter-kvm-20261001/guest.log`: PROGRAM u_ref_probe PASS fd=4
- `u-imports-ref-filter-kvm-20261001/guest.log`: LOAD_RESULT 0
- `u-imports-ref-filter-kvm-20261001/guest.log`: processed 4 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-imports-ref-filter-kvm-20261001/guest.log`: LOAD_RESULT -22

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 25 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-ref-filter-kvm-20261001.tar.gz.key-001.csv](u-imports-ref-filter-kvm-20261001.tar.gz.key-001.csv).
