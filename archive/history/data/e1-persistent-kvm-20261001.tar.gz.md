# e1-persistent-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-persistent-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 7,413,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/e1-carrier/README.md):

> The host libbpf 1.3 loader could not relocate `.addr_space.1` globals
> (`results/e1-persistent-kvm-20261001/guest.log`). Pinned libbpf resolves
> those relocations, but maps every arena into userspace before loading its
> program, which conflicts with the exclusive lease. The current harness
> precreates the arena and asks libbpf to reuse its FD, avoiding that mapping;
> the fixed first page replaces the arena globals. These are loader and source
> codegen choices, not verifier changes.

Recorded command/input/tool observations:

- `e1-persistent-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00120-g3edb90a787f8-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #7 SMP PREEMPT_DYNAMIC Thu Oct  1 09:20:52 UTC 2026
- `e1-persistent-kvm-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-persistent-kvm-20261001/guest.log`: [    2.150023] faux_driver regulatory: Direct firmware load for regulatory.db failed with error -2
- `e1-persistent-kvm-20261001/guest.log`: [    2.185026] # ebpfos-effect-services: pass:2 fail:0 skip:0 total:2
- `e1-persistent-kvm-20261001/guest.log`: [    2.187899] # Totals: pass:2 fail:0 skip:0 total:2
- `e1-persistent-kvm-20261001/guest.log`: OPEN_FAIL -4005
- `e1-persistent-kvm-20261001/qemu-exit-code.txt`: 1
- `e1-persistent-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `e1-persistent-kvm-20261001/guest.log`: POLICY_ACTIVATE_PASS

The extract contains 12 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 34 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-persistent-kvm-20261001.tar.gz.key-001.csv](e1-persistent-kvm-20261001.tar.gz.key-001.csv).
