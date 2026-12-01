# m3-batch-live-coherent-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-batch-live-coherent-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M3; stored allocation 67,047,424 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/live-coherent-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/live-coherent-summary.md):

> Raw evidence: `results/m3-batch-live-scratch-20261002/`, including `inputs.txt`,
> package logs and `char-kvm`, `dummy-kvm`, `veth-kvm` guest logs. The first run
> at `results/m3-batch-live-coherent-20261002/` passed those fixtures but hit
> `ENOSPC` during later package probes, so it produced no final table. The
> completed table is `coverage-live-coherent.tsv`.

Recorded command/input/tool observations:

- `m3-batch-live-coherent-20261002/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h '-DKBUILD_MODFILE="drivers/char/mem"' '-DKBUILD_BASENAME="mem"' '-DKBUILD_MODNAME="mem"' -D__KBUILD_MODNAME=mem -include /workspaces/repository/tools/componentizer/arch/ebpf/arena-runtime.h -fpass-plugin=/workspaces/repository/results/m3-batch-live-coherent-20261002/arena_abi_pass.so -MD -MF /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/source.d -c /workspaces/repository/kernel/drivers/char/mem.c -o /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/source.o
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/bounds.s
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/ir-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/eventfd.d -S -emit-llvm /workspaces/repository/kernel/fs/eventfd.c -o /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/eventfd.ll
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/rq-offsets.d -S /workspaces/repository/kernel/kernel/sched/rq-offsets.c -o /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/mem_fops/arch/rq-offsets.s
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h '-DKBUILD_MODFILE="drivers/char/mem"' '-DKBUILD_BASENAME="mem"' '-DKBUILD_MODNAME="mem"' -D__KBUILD_MODNAME=mem -include /workspaces/repository/tools/componentizer/arch/ebpf/arena-runtime.h -fpass-plugin=/workspaces/repository/results/m3-batch-live-coherent-20261002/arena_abi_pass.so -MD -MF /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/source.d -c /workspaces/repository/kernel/drivers/char/mem.c -o /workspaces/repository/results/m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/source.o
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:7: error: call to undeclared function '__put_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:18: error: call to undeclared function 'inb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:401:7: error: call to undeclared function '__get_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-live-coherent-20261002/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:406:3: error: call to undeclared function 'outb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.kind.module=5
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.kind.file_class=332
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.reasons.multi_tu_closure_unresolved,unmapped_import,btf_type_unverified,assembly_origin_unresolved,split_local_closure,unproved_lock_lifetime,non_wait_blocking=1
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.reasons.unproved_anchor,owned_struct_unobserved,unmapped_import,btf_type_unverified,assembly_origin_unresolved,split_local_closure,unproved_lock_lifetime=1
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.reasons.btf_type_unverified,assembly_origin_unresolved,split_local_closure=1
- `m3-batch-live-coherent-20261002/planner-coverage.tsv`: counts.reasons.unmapped_import,btf_type_unverified,assembly_origin_unresolved,split_local_closure,unproved_lock_lifetime=1
- `m3-batch-live-coherent-20261002/veth-kvm/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `m3-batch-live-coherent-20261002/veth-kvm/guest.log`: M2_ORACLE_PASS packets=23 fault_rollback=1 component_entries=6
- `m3-batch-live-coherent-20261002/dummy-kvm/qemu-exit-code.txt`: 1
- `m3-batch-live-coherent-20261002/dummy-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-batch-live-coherent-20261002/dummy-kvm/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `m3-batch-live-coherent-20261002/dummy-kvm/guest.log`: M2_ORACLE_PASS packets=20 fault_rollback=1 component_entries=22

The extract contains 2,865 observation/field/table rows from 48 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,576 regular files and read 327 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-batch-live-coherent-20261002.tar.gz.key-001.csv](m3-batch-live-coherent-20261002.tar.gz.key-001.csv).
