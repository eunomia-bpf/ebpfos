# e1-persistent-local-libbpf-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/e1-persistent-local-libbpf-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream E1; stored allocation 8,916,992 bytes.

This attempted to load the persistent E1 pipe component using the local libbpf build in a Linux guest. The kernel reported 7.1.8-00120-g3edb90a787f8-dirty and Clang was Ubuntu 18.1.3. PROGRAM e1_pipe_component FAIL fd=-2 and LOAD_RESULT -22 show that this attempt stopped at loading; POLICY_ACTIVATE_PASS is a separate setup result. QEMU exit 1 does not turn this failed component load into a successful pipe workload. No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is e1 persistent local libbpf kvm 20261001. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00120-g3edb90a787f8-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #7 SMP PREEMPT_DYNAMIC Thu Oct  1 09:20:52 UTC 2026
- `e1-persistent-local-libbpf-kvm-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: [    1.697628] faux_driver regulatory: Direct firmware load for regulatory.db failed with error -2
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: [    1.719735] # ebpfos-effect-services: pass:2 fail:0 skip:0 total:2
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: [    1.721784] # Totals: pass:2 fail:0 skip:0 total:2
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: PROGRAM e1_pipe_component FAIL fd=-2
- `e1-persistent-local-libbpf-kvm-20261001/qemu-exit-code.txt`: 1
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: POLICY_ACTIVATE_PASS
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `e1-persistent-local-libbpf-kvm-20261001/guest.log`: LOAD_RESULT -22

The extract contains 15 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [e1-persistent-local-libbpf-kvm-20261001.tar.gz.key-001.csv](e1-persistent-local-libbpf-kvm-20261001.tar.gz.key-001.csv).
