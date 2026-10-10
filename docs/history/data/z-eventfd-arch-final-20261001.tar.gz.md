# z-eventfd-arch-final-20261001.tar.gz

Recorded 2026-10-10 from `results/z-eventfd-arch-final-20261001.tar.gz`. Run date 2026-10-01 (name); lane Z; stored allocation 217,088 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/STATUS.md):

> - Target: unmodified pinned `fs/eventfd.c` first; pipe follows. Arena compat is isolation, not verification.
> - Arch front end: 50 generic and 18 local headers; BPF-target generated headers; normal x86 Kbuild and BPF arch both run the LLVM pass. Raw: `results/z-eventfd-kbuild-20261001/`, `results/z-eventfd-arch-final-20261001/`.
> - E2: `eventfd_ctx`, 25 exact crossings, two families. Five owned scalar-field accesses now use arena AS1, rooted by handle→offset map; IR verifies and BPF backend emits ELF: `results/z-file-flags-20261001/`.
> - Imports lowered: bounded user copy, `_copy_to_iter`, both E2 `file.f_flags` loads. Kernel services `e0a0c8728`, `0f137cdfc`; IRQ-safe per-kind counter transaction `24d7e24f6` builds and its KUnit scope test passes in four-vCPU KVM (`results/z-irq-e1-kvm-20261001/guest.log`).
> - Stock Linux 7.1.8, four-vCPU KVM: root map create/lookup, AS1 write/read, remove execute (`results/z-arena-root-kvm-20261001/guest8/guest.log`: load 0, run 0/retval 0).
> - Pinned L1, four-vCPU KVM: extended BTF-generated route attached to live eventfd; Linux fallback write/poll/read and routed close pass (`results/z-route-kvm-20261001/guest2/guest.log`). No component takeover.
> - Full generated eventfd ELF: `results/z-eventfd-full-open-20261001/guest.log` records libbpf `OPEN_FAIL -95` on `.spinlock.text` before verifier; no BPF entry yet.
> - Generic LLVM CFG spin audit runs through Clang `-fpass-plugin` and identifies both wait calls inside read/write locks; strict mode rejects them (`results/z-spin-clang-20261001/`, `results/z-spin-audit-20261001/`). No spin section has b [context excerpt ends]

Recorded command/input/tool observations:

- `z-eventfd-arch-final-20261001/clang-version.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `z-eventfd-arch-final-20261001/bounds-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-eventfd-arch-final-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pi
- `z-eventfd-arch-final-20261001/object-command.txt`: clang --target=bpf -mcpu=v3 -O2 -g -nostdinc -D__KERNEL__ -std=gnu11 -fms-extensions -fno-strict-aliasing -I /workspaces/repository/tools/componentizer/arch/ebpf/include -I /workspaces/repository/results/z-eventfd-arch-final-20261001/overlay -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include -I /workspaces/repository/results/e2-ir-20261001/pinned-source/include/uapi -include /workspaces/repository/results/e2-ir-20261001/pinned-source/include/linux/compiler-version.h -include /workspaces/repository/results/e2-ir-20261001/pi

Observed results (source statements, including failed attempts):

- `z-eventfd-arch-final-20261001/eventfd-layout.tsv`: rows=4
- `z-eventfd-arch-final-20261001/eventfd-package.tsv`: rows=32
- `z-eventfd-arch-final-20261001/eventfd-package.tsv`: counts.kind.definition=4
- `z-eventfd-arch-final-20261001.tar.gz:artifact-counts`: regular_files=21
- `z-eventfd-arch-final-20261001.tar.gz:artifact-counts`: member_bytes=2053314
- `z-eventfd-arch-final-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 773 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- z-eventfd-arch-final-20261001/eventfd-layout.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [z-eventfd-arch-final-20261001.tar.gz.001.csv](z-eventfd-arch-final-20261001.tar.gz.001.csv).
