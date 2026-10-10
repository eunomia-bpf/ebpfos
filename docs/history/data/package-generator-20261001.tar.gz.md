# package-generator-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/package-generator-20261001.tar.gz`. Run date 2026-10-01 (name); lane PACKAGE; stored allocation 409,534,464 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/package/STATUS.md](../../../docs/history/toolchain-before-end-state/package/STATUS.md):

> - `generate.py` resolves planner slots (or source initializers omitted from P's selected cut) against pinned-kernel BTF and route IDs. It emits frame wrappers and method masks; `seal.py` emits the ELF, effect IDs/names, policy and admission record.
> - Real 4-vCPU KVM, stock verifier: `results/package-generator-20261001/{char,dummy}-kvm-fresh/guest.log` and `veth-kvm/guest.log`. Null, zero, full, dummy and veth pass live takeover, fault rollback and native return. Arena compat provides isolation, not verification.
> - `build.py` now compiles unchanged source, lowers effects, probes individual route methods, links and seals with no old source build script. Exact generated packages pass the three KVM fixtures: `results/package-generator-20261001/build-{char,dummy,veth}-kvm/guest.log` (five earlier targets). Veth mask is `0x92` (xmit, MAC, iflink). `veth_get_stats64` is excluded after the net effect pass aborts; raw log is under `build-veth/methods/veth_get_stats64/effects.log`.
> - `experiments/modules/batch/run.py --generated-packages` now attempts the package builder for every compiling row and loads only generated artifacts in workload fixtures. Coherent 4-vCPU KVM batch: `results/package-generator-20261001/batch-generated-complete/`; 19 rows, 5/5 earlier takeovers retained, 0 new. Summary: `batch-summary.md`.
> - BTF-checked plans and masks emit for all four published route structs. Executable wrappers cover file and net routes. Block scalar frames do not carry the native callback pointers; package builds now report that boundary instead of casting object handles to pointers. Block imports remain unresolved, so no new block package loads. The selected P contract omits char/veth; unchanged C table initializers are read and marked as that origin.
> - Next: lower the observed brd and null_blk imports through typed L1 effects, then prove their workload oracles; the current generated batch result remains 5 retained and 0 new.
> - P x86 Kbuild IR now compiles 19/19 batch rows; the generated package builder can lower individual x86 closures through P's front-end rules and U's bound-import pass. The x86 packages do not yet cover a complete takeover route. The KVM batch retains 5/5 earlier generated-package takeovers, adds 0/14; raw `results/m2-x86-20261001/batch-full/`, summary `x86-batch-summary.md`.

From [docs/history/toolchain-before-end-state/package/batch-summary.md](../../../docs/history/toolchain-before-end-state/package/batch-summary.md):

> - Command: `python3 experiments/modules/batch/run.py --run results/package-generator-20261001/batch-generated-complete --build .build/kernel-x86_64 --table results/package-generator-20261001/batch-generated-complete-coverage.tsv --generated-packages`.
> - Real 4-vCPU KVM guests booted the coherent shared image `7.1.8-00160-g77f43346be62`; modules had matching version magic. Compiler: Ubuntu Clang 18.1.3. The stock kernel verifier admitted each generated workload provider.
> - **Retained: 5/5** earlier takeovers: `null_fops`, `zero_fops`, `full_fops`, `dummy`, `veth`. **New: 0/14** additional candidate rows. Across all 19 rows, 9 translation units compiled; generated package builds passed for those five and failed for the other four. The five packages loaded and took over a live object with fault rollback and return to native.
> - Generated packages: grouped character tables, 477 BPF instructions, mask `0xce`; dummy, 81 instructions, mask `0x7e` and all six post-init ops entered; veth, 86 instructions, mask `0x92` (xmit, MAC, iflink), with namespace traffic crossing native, missing-provider fallback, component and native return. Its `get_stats64` method was excluded after the net effect pass aborted on an unlowered kernel call.
> - The same generated veth package also passed GRO and XDP_PASS KVM oracles; each counted five advanced-mode calls through the registered native handle and passed rollback. Raw: `results/package-generator-20261001/veth-generated-{gro,xdp}-kvm/guest.log`.
> - No new live takeover: `brd` retains unresolved non-effect imports (`bio_endio`, `brd_do_discard`, `brd_rw_bvec`, `op_is_discard`); generated builds for `rng_chrdev_ops`, `mem_fops`, and `memory_fops` abort in iterator-effect lowering, and `memory_fops` also rebinds its file ops on open. `null_blk` has a generated `blk_mq_ops` frame wrapper, but its callback retains unresolved imports and its whole-unit BPF codegen failed. Other first failures are in the raw row table.
> - Raw evidence: `results/package-generator-20261001/batch-generated-complete/` and `results/package-generator-20261001/batch-generated-complete-coverage.tsv`. The earlier run under `batch-generated/` is excluded because its boot image and modules had different version magic; its character package also used planner row order instead of handle order. Both faults were corrected before this rerun.

Recorded command/input/tool observations:

- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: [    0.000000] Linux version 7.1.8-00160-g77f43346be62 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #47 SMP PREEMPT_DYNAMIC Thu Oct  1 13:35:12 UTC 2026
- `package-generator-20261001/veth-generated-gro-kvm/command.txt`: image=/workspaces/repository/.build/kernel-x86_64/arch/x86/boot/bzImage
- `package-generator-20261001/veth-generated-gro-kvm/command.txt`: build=.build/kernel-x86_64
- `package-generator-20261001/veth-generated-gro-kvm/command.txt`: run=/workspaces/repository/results/package-generator-20261001/veth-generated-gro-kvm
- `package-generator-20261001/batch-generated-complete/inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h '-DKBUILD_MODFILE="drivers/char/mem"' '-DKBUILD_BASENAME="mem"' '-DKBUILD_MODNAME="mem"' -D__KBUILD_MODNAME=mem -include /workspaces/repository/tools/componentizer/arch/ebpf/arena-runtime.h -fpass-plugin=/workspaces/repository/results/package-generator-20261001/batch-generated-complete/arena_abi_pass.so -MD -MF /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/source.d -c /workspaces/repository/kernel/drivers/char/mem.c -o /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/source.o
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h -MD -MF /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/bounds.d -S /workspaces/repository/kernel/kernel/bounds.c -o /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/bounds.s

Observed results (source statements, including failed attempts):

- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:7: error: call to undeclared function '__put_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:381:18: error: call to undeclared function 'inb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:401:7: error: call to undeclared function '__get_user'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/port_fops/compile.log`: /workspaces/repository/kernel/drivers/char/mem.c:406:3: error: call to undeclared function 'outb'; ISO C99 and later do not support implicit function declarations [-Wimplicit-function-declaration]
- `package-generator-20261001/veth-generated-gro-kvm/qemu-exit-code.txt`: 1
- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `package-generator-20261001/veth-generated-gro-kvm/guest.log`: M2_ORACLE_PASS packets=23 fault_rollback=1 component_entries=6
- `package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/arch/overlay -I /workspaces/repository/kernel/include -I /workspaces/repository/kernel/include/uapi -include /workspaces/repository/kernel/include/linux/compiler-version.h -include /workspaces/repository/kernel/include/linux/kconfig.h '-DKBUILD_MODFILE="drivers/char/mem"' '-DKBUILD_BASENAME="mem"' '-DKBUILD_MODNAME="mem"' -D__KBUILD_MODNAME=mem -include /workspaces/repository/tools/componentizer/arch/ebpf/arena-runtime.h -fpass-plugin=/workspaces/repository/results/package-generator-20261001/batch-generated-complete/arena_abi_pass.so -MD -MF /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/source.d -c /workspaces/repository/kernel/drivers/char/mem.c -o /workspaces/repository/results/package-generator-20261001/batch-generated-complete/class/drivers/char/mem.c/mem_fops/source.o
- `package-generator-20261001/char-kvm-fresh/guest.log`: M3_SOURCE_TAKEOVER_PASS name=full
- `package-generator-20261001/char-kvm-fresh/guest.log`: M3_CHAR_NATIVE_PASS
- `package-generator-20261001/dummy-kvm-fresh/qemu-exit-code.txt`: 1
- `package-generator-20261001/dummy-kvm-fresh/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `package-generator-20261001/dummy-kvm-fresh/guest.log`: M2_STOCK_VERIFIER_PASS provider_fd=5
- `package-generator-20261001/dummy-kvm-fresh/guest.log`: M2_ORACLE_PASS packets=20 fault_rollback=1 component_entries=22

The extract contains 5,478 observation/field/table rows from 126 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 31,137 regular files and read 1,000 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- package-generator-20261001/batch-generated-complete/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- package-generator-20261001/batch-generated-coherent/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- package-generator-20261001/batch-generated-all/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- package-generator-20261001/batch-generated-final/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending
- package-generator-20261001/batch-generated/planner-coverage.tsv: structured text exceeds the preview; full table extraction pending

CSV extracts: [package-generator-20261001.tar.gz.key-001.csv](package-generator-20261001.tar.gz.key-001.csv).
