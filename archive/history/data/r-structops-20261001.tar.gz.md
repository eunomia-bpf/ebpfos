# r-structops-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/r-structops-20261001.tar.gz`. Run date 2026-10-01 (name); workstream R; stored allocation 78,905,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/structops-eval/README.md](../../../docs/history/runtime-before-end-state/structops-eval/README.md):

> Raw 4-vCPU, 1-GiB KVM output: `results/r-structops-20261001/probe-kvm-2/`.
> Both registrations have `wrapper_id=-2`; both verifier logs say
> `attach_btf_id ... is not a supported struct`. The kernel's generic
> struct_ops registration has a 64-member ceiling, so the 86-member
> `net_device_ops` table would also fail a new registration without changing
> that stock structural limit. Its registration and any live-object binding
> would require subsystem callbacks. No kernel changes were made for this probe.

Recorded command/input/tool observations:

- `r-structops-20261001/net-bench/guest.log`: [    0.000000] Linux version 7.1.8-00162-gdf16121768f2-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #48 SMP PREEMPT_DYNAMIC Thu Oct  1 19:12:51 UTC 2026
- `r-structops-20261001/net-bench/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `r-structops-20261001/net-bench/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `r-structops-20261001/net-bench/command.txt`: run=/workspaces/repository/results/r-structops-20261001/net-bench
- `r-structops-20261001/net-bench-2/guest.log`: [    0.000000] Linux version 7.1.8-00163-g596e8f0f5780-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #49 SMP PREEMPT_DYNAMIC Thu Oct  1 19:18:13 UTC 2026
- `r-structops-20261001/net-bench-2/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `r-structops-20261001/net-bench-2/command.txt`: build=/workspaces/repository/.build/kernel-x86_64
- `r-structops-20261001/net-bench-2/command.txt`: run=/workspaces/repository/results/r-structops-20261001/net-bench-2

Observed results (source statements, including failed attempts):

- `r-structops-20261001/net-bench/guest.log`: M2_ORACLE_FAIL step=ifindex errno=19 No such device
- `r-structops-20261001/modules-build.log`: ERROR: modpost: missing MODULE_LICENSE() in drivers/net/dummy.o
- `r-structops-20261001/modules-build.log`: ERROR: modpost: missing MODULE_LICENSE() in drivers/net/veth.o
- `r-structops-20261001/modules-build.log`: ERROR: modpost: "__SCK__cond_resched" [drivers/net/dummy.ko] undefined!
- `r-structops-20261001/probe-kvm-build.log`: STRUCTOPS_KVM_PASS console=/workspaces/repository/results/r-structops-20261001/probe-kvm/console.log
- `r-structops-20261001/net-bench/qemu-exit-code.txt`: 1
- `r-structops-20261001/net-bench/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `r-structops-20261001/net-bench-2/qemu-exit-code.txt`: 1
- `r-structops-20261001/net-bench-2/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `r-structops-20261001/net-bench-3/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `r-structops-20261001/net-bench-3/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `r-structops-20261001/net-bench-3/guest.log`: M2_ORACLE_PASS packets=45320 fault_rollback=1 component_entries=15122
- `r-structops-20261001/probe-kvm-2/console.log`: [    0.000000] Command line: console=ttyS0 panic=-1 kunit.enable=0
- `r-structops-20261001/probe-kvm-2/console.log`: processed 0 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `r-structops-20261001/probe-kvm-2/console.log`: STRUCTOPS_UNREGISTERED_PASS targets=2

The extract contains 129 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,465 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [r-structops-20261001.tar.gz.key-001.csv](r-structops-20261001.tar.gz.key-001.csv).
