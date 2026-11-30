# Direction flag at interrupt entry and return

Question: does a C interrupt callback inherit the interrupted x86 direction
flag, and does clearing it for C entry destroy the caller's saved state?

Setup: one native module in a four-vCPU, 512 MiB KVM guest. A worker pinned
to CPU 1 disables preemption and local IRQs, arms a 500 µs pinned hard timer,
and enters a bounded assembly window. Sixty-four trials each leave DF clear
or execute `STD`, then enable IRQs and spin for the callback. Assembly reads
flags immediately after enabling IRQs and after callback return, then
executes `CLD` in the set-mode window and `CLI` in both windows before
returning to C, even if the loop expires. The final fixture uses separate
assembly windows for clear and set modes.
No C call executes with DF set. Ordinary C code restores the original IRQ
and preemption state afterward. A ten-million-iteration bound permits
reporting failed delivery without leaving DF set.

The actual hard-timer callback reads its live flags and `get_irq_regs()`'s
saved frame, then uses `REP MOVSB` to copy 16 bytes forward between guarded
64-byte arrays at offset 16. Both forward and backward pointer movement
would stay within these arrays. It records copied bytes, pointer advances,
remaining count and guards. The worker cancels/joins every timer before
reusing data; init joins the worker before module removal. No replacement
entry path or kernel change is used.

Result: final run `-03` passes **128 cases / 128 actual hard interrupts**,
guest exit zero. Both earlier runs also pass the same 128 cases each.

| Caller mode, 64 cases each | DF before interrupt | Saved frame DF | C callback DF | DF after return |
|---|---|---|---|---|
| Clear | 0 | 0 | 0 | 0 |
| Set with STD | 1 | 1 | 0 | 1 |

Every saved frame exists. The callback copies all 16 bytes correctly and
advances source/destination by +16 in all 128 cases: 2,048 matching copied
bytes, zero remaining count and guard changes. Thus DF-set saved frames
coexist with forward copying at C entry in all 64 set-mode cases.
All callbacks run on CPU 1 with hardirq mask 65,536 and preemption count
65,537, while the task scope's preemption count is 1. IF is set in the
armed window, saved frame and resumed window, and clear in the callback.
The CSV's `*_irq` fields are **IF-bit values**, where 1 means enabled.
Explicit cleanup leaves DF/IF clear before C resumes; final ambient DF is
clear and original IF/preemption state is restored. Context errors,
timeouts and expected-outcome failures are zero. No compiler warning,
guest BUG/WARNING or clock-watchdog notice was found in the final run.
Earlier builds have the objtool diagnostics recorded below.

Final submission-to-callback wait medians are 528.210/527.985 µs for
clear/set modes, spanning 514.460–560.580 µs. They include the requested 500 µs timer,
entry, callback work and clocks. They are not isolated entry or flag-operation
costs and supply no compiled or physical-interrupt latency.

Initial run `-01` has an objtool `redundant CLD` warning at `worker+0x142`
for its explicit clear-mode baseline instruction. Removing that instruction
in `-02` exposed the same warning at `worker+0x155` in the shared cleanup.
Both runs still pass all flag/copy observations. The final fixture splits
clear/set assembly paths, clearing DF only after the explicit STD path;
`-03` has no build warning. Earlier source versions, build diagnostics and
observations remain recorded. Across all three boots: **384 interrupts,
6,144 matching copied bytes and 192 restored set-DF windows**. This was a
fixture correction, with no product or verifier change.
[Objtool lesson](../../../../../archive/lessons/objtool-redundant-cld-in-controls.md).

What it teaches: an interrupted frame's flags describe what return must
restore, rather than the machine state under which C currently executes.
The image's x86 IDT-entry macro executes `CLD` before calling C; its return
path restores the interrupted flags. Source inspection explains the
measured distinction; this control does not trace individual entry/return
instructions. [Image-revision entry assembly](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/entry/entry_64.S).
Compiled entry must preserve that normalization and return state, and
string-operation lowering must use the active direction state rather than
a saved-frame field. [Lesson](../../../../../archive/lessons/interrupt-direction-flag-versus-saved-frame.md).
This is a native kernel-to-hardirq control, not BPF admission, syscall/NMI
entry, exception nesting or a general flags-preservation proof.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs. Module GCC
13.3.0 uses frozen `b809cfaaf37b` headers and image-generated headers; the
carrier uses BusyBox 1.36.1. Existing image/build tools at
`.build/kvm-test-kernel-x86_64/` were read in place. No canonical IR/BTF/image
was copied, no BPF compiler/verifier/JIT or compiled component ran, and no
product/kernel path changed. Retained disassembly contains the explicit
STD/CLD, STI/CLI and REP MOVSB operations.

Raw: `results/px3-interrupt-direction-flag-20261010-01/` and
`results/px3-interrupt-direction-flag-20261010-02/` retain 13 compressed files
each; `results/px3-interrupt-direction-flag-20261010-03/` retains 11.
They retain unchanged consoles, complete kernel/CPU archives, modules,
disassembly, build logs, frozen headers, config/compiler headers, commands
and summaries. The first two also retain their source versions and recovery
metadata. Their exact `[    1.504325] reboot: Power down` and
`[    1.794415] reboot: Power down` insertions caused `Incorrect padding`
after zero guest exits. Removing only those insertions recovered separate
archives with full passing gzip checksums; neither had an original decoded
archive. The final original archive also passes its full checksum and
needed no recovery. Neither parsing recovery reran a guest; the subsequent
boots tested the stated source changes. Adjacent
[measurements.csv](measurements.csv) commits **404 rows / 54,457 bytes**:
all 384 cases, setup/results, CPU/exits, both objtool warnings and both
original decoder errors, exact notices and recoveries. This README analyzes
all three runs; raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/interrupt-direction-flag/run.py --out
results/px3-interrupt-direction-flag-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
