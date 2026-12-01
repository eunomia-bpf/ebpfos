# z-arena-root-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/z-arena-root-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream Z; stored allocation 52,494,336 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/z-componentizer/README.md):

> In real four-vCPU KVM on stock Linux 7.1.8, the arena-root probe loads and executes create/lookup, an address-space-1 write/read, and remove (`results/z-arena-root-kvm-20261001/guest8/guest.log`: `LOAD_RESULT 0`, `TEST_RESULT 0 RETVAL 0`). The extended route on the pinned L1 kernel passes live eventfd write/poll/read through Linux fallback and routed close (`results/z-route-kvm-20261001/guest2/guest.log`); no component takeover is claimed.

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

- `z-arena-root-kvm-20261001/guest5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest8/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest7/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026
- `z-arena-root-kvm-20261001/guest4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #1 SMP PREEMPT Thu Oct  1 07:43:39 UTC 2026

Observed results (source statements, including failed attempts):

- `z-arena-root-kvm-20261001/guest5/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `z-arena-root-kvm-20261001/guest5/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `z-arena-root-kvm-20261001/guest/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `z-arena-root-kvm-20261001/guest/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `z-arena-root-kvm-20261001/guest5/qemu-exit-code.txt`: 1
- `z-arena-root-kvm-20261001/guest5/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `z-arena-root-kvm-20261001/guest5/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `z-arena-root-kvm-20261001/guest5/guest.log`: processed 94 insns (limit 1000000) max_states_per_insn 0 total_states 10 peak_states 10 mark_read 0
- `z-arena-root-kvm-20261001/guest4/qemu-exit-code.txt`: 1
- `z-arena-root-kvm-20261001/guest4/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `z-arena-root-kvm-20261001/guest4/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `z-arena-root-kvm-20261001/guest4/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `z-arena-root-kvm-20261001/guest4/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `z-arena-root-kvm-20261001/guest4/guest.log`: processed 94 insns (limit 1000000) max_states

The extract contains 56 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 127 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [z-arena-root-kvm-20261001.tar.gz.key-001.csv](z-arena-root-kvm-20261001.tar.gz.key-001.csv).
