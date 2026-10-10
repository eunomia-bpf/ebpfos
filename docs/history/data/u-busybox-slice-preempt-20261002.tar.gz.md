# u-busybox-slice-preempt-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-busybox-slice-preempt-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 36,265,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-PREEMPT-PAIR.md](../../../experiments/u-imports/BUSYBOX-PREEMPT-PAIR.md):

> The matching image and IR are those in
> `../m2-busybox-set/slice.md`, image SHA-256
> `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
> Clang and LLVM are 18.1.3. The stock verifier ran in a real four-vCPU KVM
> guest. Raw paired runs and guest logs are in
> `results/u-busybox-slice-preempt-20261002/`.

Recorded command/input/tool observations:

- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-slice-preempt-20261002/candidate-direct/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-slice-preempt-20261002/candidate-direct/work/12250/arena_abi.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/abi.so -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-arena-abi,verify /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12250/linked.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12250/abi.bc
- `u-busybox-slice-preempt-20261002/candidate-direct/work/13396/arena_abi.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/abi.so -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-arena-abi,verify /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/13396/linked.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/13396/abi.bc
- `u-busybox-slice-preempt-20261002/candidate-direct/work/4763/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/4763/callbacks.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/objects/4763.o
- `u-busybox-slice-preempt-20261002/candidate-direct/work/12272/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12272/abi.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/objects/12272.o
- `u-busybox-slice-preempt-20261002/candidate-direct/work/12272/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12272/abi.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12272/codegen.s
- `u-busybox-slice-preempt-20261002/candidate-direct/work/12679/arena_abi.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/abi.so -passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-arena-abi,verify /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12679/linked.bc -o /workspaces/repository/results/u-busybox-slice-preempt-20261002/candidate-direct/work/12679/abi.bc

Observed results (source statements, including failed attempts):

- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `u-busybox-slice-preempt-20261002/candidate-direct/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-slice-preempt-20261002/kfunc-probe/qemu-exit-code.txt`: 0
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `u-busybox-slice-preempt-20261002/kfunc-probe/guest.log`: processed 4 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.kind.asm=572
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.kind.intrinsic=2
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.kind.module_asm=384
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-slice-preempt-20261002/control/machine-table.tsv`: counts.call_kind.module=384

The extract contains 39,244 observation/field/table rows from 43 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 393 regular files and read 271 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-slice-preempt-20261002/candidate-direct/work/12250/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/13396/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/4763/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/12272/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/12679/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/5044/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/5043/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-slice-preempt-20261002/candidate-direct/work/5041/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

24 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-busybox-slice-preempt-20261002.tar.gz.key-001.csv](u-busybox-slice-preempt-20261002.tar.gz.key-001.csv), [u-busybox-slice-preempt-20261002.tar.gz.key-002.csv](u-busybox-slice-preempt-20261002.tar.gz.key-002.csv), [u-busybox-slice-preempt-20261002.tar.gz.key-003.csv](u-busybox-slice-preempt-20261002.tar.gz.key-003.csv), [u-busybox-slice-preempt-20261002.tar.gz.key-004.csv](u-busybox-slice-preempt-20261002.tar.gz.key-004.csv), [u-busybox-slice-preempt-20261002.tar.gz.key-005.csv](u-busybox-slice-preempt-20261002.tar.gz.key-005.csv).
