# z-spin-full-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/z-spin-full-20261001.tar.gz`. Run date 2026-10-01 (name); workstream Z; stored allocation 409,600 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> The audit now records typed memory effects as well. In the full arena/import/package build, both read and write update `eventfd_ctx.count` in arena address space 1 while holding the source lock, and both have a sleeping wait on another path (`results/z-spin-full-20261001/spin-regions.tsv`, `component.o`). It conservatively rejects unresolved calls as possible effects. E1's new handle-scoped `bpf_ebpfos_effect_locked_u64_irqsave` keeps a scalar slot under an IRQ-safe kernel lock for one call; moving the count into that slot still requires generated migration and a CFG transformation that revalidates source branches on transaction mismatch. The current pass does neither.

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md):

> - Target: unmodified pinned `fs/eventfd.c` first; pipe follows. Arena compat is isolation, not verification.
> - Arch front end: 50 generic and 18 local headers; BPF-target generated headers; normal x86 Kbuild and BPF arch both run the LLVM pass. Raw: `results/z-eventfd-kbuild-20261001/`, `results/z-eventfd-arch-final-20261001/`.
> - E2: `eventfd_ctx`, 25 exact crossings, two families. Five owned scalar-field accesses now use arena AS1, rooted by handle→offset map; IR verifies and BPF backend emits ELF: `results/z-file-flags-20261001/`.
> - Imports lowered: bounded user copy, `_copy_to_iter`, both E2 `file.f_flags` loads. Kernel services `e0a0c8728`, `0f137cdfc`; IRQ-safe per-kind counter transaction `24d7e24f6` builds and its KUnit scope test passes in four-vCPU KVM (`results/z-irq-e1-kvm-20261001/guest.log`).
> - Stock Linux 7.1.8, four-vCPU KVM: root map create/lookup, AS1 write/read, remove execute (`results/z-arena-root-kvm-20261001/guest8/guest.log`: load 0, run 0/retval 0).
> - Pinned L1, four-vCPU KVM: extended BTF-generated route attached to live eventfd; Linux fallback write/poll/read and routed close pass (`results/z-route-kvm-20261001/guest2/guest.log`). No component takeover.
> - Full generated eventfd ELF: `results/z-eventfd-full-open-20261001/guest.log` records libbpf `OPEN_FAIL -95` on `.spinlock.text` before verifier; no BPF entry yet.
> - Generic LLVM CFG spin audit runs through Clang `-fpass-plugin` and identifies both wait calls inside read/write locks; strict mode rejects them (`results/z-spin-clang-20261001/`, `results/z-spin-audit-20261001/`). No spin section has been outlined yet.
> - Typed audit of the full arena build finds `eventfd_ctx.count` AS1 reads/writes inside source locks plus unresolved wake/task effects (`results/z-spin-full-20261001/spin-regions.tsv`). E1's scalar transaction is pinned at kernel `716cc3f15`; lowering must migrate count to the kernel slot and retry source decisions on mismatch.
> - Boundary: stock verifier rejects the earlier arena pointer argument (`results/e1-locked-20261001/arena-probe/guest.log`: `R3 type=arena expected=fp`, 17 insns). The new slot effect does not operate on AS1 count. Spin read/write also contain waits, wake callbacks and task-field writes, so strict outliner rejects both. No safe generated provider entry or live takeover yet.
> - Remaining: automatically outline IRQ lock/wait/wake critical sections into safe transactions; lower task/lifetime imports; generate entry and migration (count/flags and native retirement), then admit and compare traces. Manual inputs: four entry names, E2 tables, `file.private_data` anchor.

Recorded command/input/tool observations:

- `z-spin-full-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `z-spin-full-20261001/link-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -S -emit-llvm /workspaces/repository/tools/componentizer/arena_roots.bpf.c -o /workspaces/repository/results/z-spin-full-20261001/arena_roots.ll
- `z-spin-full-20261001/link-command.txt`: llvm-link /workspaces/repository/results/z-spin-full-20261001/eventfd.ll /workspaces/repository/results/z-spin-full-20261001/arena_roots.ll -S -o /workspaces/repository/results/z-spin-full-20261001/component.ll
- `z-spin-full-20261001/link-command.txt`: opt -passes=verify -disable-output /workspaces/repository/results/z-spin-full-20261001/component.ll
- `z-spin-full-20261001/link-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -c /workspaces/repository/results/z-spin-full-20261001/component.ll -o /workspaces/repository/results/z-spin-full-20261001/component.o
- `z-spin-full-20261001/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-spin-full-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/kconfig.h -MD -MF /workspaces/repository/results/z-spin-full-20261001/bounds.d -S /workspaces/repository/results/e2-ir-20261001/pinned-source/kernel/bounds.c -o /workspaces/repository/results/z-spin-full-20261001/bounds.s
- `z-spin-full-20261001/ir-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-spin-full-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/kconfig.h -MD -MF /workspaces/repository/results/z-spin-full-20261001/eventfd.d -fpass-plugin=/workspaces/repository/results/z-arena-pass-20261001/componentizer.so -fpass-plugin=/tmp/z-spin-pass.so -S -emit-llvm /workspaces/repository/results/e2-ir-20261001/pinned-source/fs/eventfd.c -o /workspaces/repository/results/z-spin-full-20261001/eventfd.ll
- `z-spin-full-20261001/rq-offsets-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-spin-full-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/kconfig.h -MD -MF /workspaces/repository/results/z-spin-full-20261001/rq-offsets.d -S /workspaces/repository/results/e2-ir-20261001/pinned-source/kernel/sched/rq-offsets.c -o /workspaces/repository/results/z-spin-full-20261001/rq-offsets.s

Observed results (source statements, including failed attempts):

- `z-spin-full-20261001/eventfd-layout.tsv`: 3 data rows; columns: llvm_type, class, bytes, align
- `z-spin-full-20261001/eventfd-package.tsv`: 48 data rows; columns: kind, function, target, location
- `z-spin-full-20261001/ir-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-spin-full-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/kconfig.h -MD -MF /workspaces/repository/results/z-spin-full-20261001/eventfd.d -fpass-plugin=/workspaces/repository/results/z-arena-pass-20261001/componentizer.so -fpass-plugin=/tmp/z-spin-pass.so -S -emit-llvm /workspaces/repository/results/e2-ir-20261001/pinned-source/fs/eventfd.c -o /workspaces/repository/results/z-spin-full-20261001/eventfd.ll
- `z-spin-full-20261001/eventfd-arena.tsv`: 15 data rows; columns: function, class, field_index, result, location
- `z-spin-full-20261001/eventfd-roots.tsv`: 11 data rows; columns: function, field_index, root, location
- `z-spin-full-20261001/spin-regions.tsv`: 43 data rows; columns: function, line, kind, detail
- `z-spin-full-20261001/eventfd-inventory.tsv`: 81 data rows; columns: kind, function, class, address_space, location
- `z-spin-full-20261001/eventfd-imports.tsv`: 3 data rows; columns: function, import, result

The extract contains 238 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [z-spin-full-20261001.tar.gz.key-001.csv](z-spin-full-20261001.tar.gz.key-001.csv).
