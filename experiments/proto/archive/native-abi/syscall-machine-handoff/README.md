# SYSCALL changes privilege before the machine-state handoff is complete

Question: on an actual user-to-kernel SYSCALL, do kernel privilege and segment
selectors establish kernel GS ownership, page tables and stack? Is SWAPGS
alone sufficient before calling a native test component?

Setup: one native x86 KVM guest enters CPL 3 with `IRETQ`, performs 64 tested
SYSCALL/SYSRET round trips, then one additional terminating SYSCALL for the
report. STAR/LSTAR select a CPL-0 entry; FMASK is configured to clear IF/DF; tested user flags already have both clear. Assembly records
state before any stack use, then calls the same native C++ component at three
stages: before handoff, after SWAPGS alone, and after explicit kernel CR3/RSP
selection. Each component writes four volatile stack words and reads `gs:0`.
The host records RIP, CS/SS, RFLAGS, GS base, CR3 and RSP at all 192 boundaries.

Two 4-KiB page-table trees share identity mappings except virtual `0x30000`:
the kernel root maps physical `0x30000`, while the user root maps physical
`0x70000`. These pages contain their own distinct addresses. GS starts at the
user slot `0x60000`; KERNEL_GS_BASE names virtual `0x30000`. User RSP is
`0x180000`, kernel RSP `0x1f0000`. Before each SYSCALL, the user loop fills
512 bytes below its stack pointer with a canary. A snapshot before/after the
fully handed-off component compares all 64 words. Both roots/pages stay alive.

Result: one real KVM run completes **64 tested round trips and 192 component
calls**, with zero unexpected failures. All entry checkpoints show CS 8/SS 16
and CPL 0; IF/DF are clear. Their other machine state is:

| Component stage | GS base | CR3 | RSP before call | `gs:0` value | Scratch owner, 64 calls |
|---|---|---|---|---|---|
| Immediately after SYSCALL | `0x60000` | `0x4000` user | `0x180000` | `0x60000` | User stack |
| After SWAPGS only | `0x30000` | `0x4000` user | `0x180000` | `0x70000` | User stack |
| After CR3 and RSP selection | `0x30000` | `0x1000` kernel | `0x1f0000` | `0x30000` | Kernel stack |

Both premature stages read the wrong slot in all 64 calls. The second has the
intended GS virtual base but still reaches the other physical page. All 64
fully handed-off calls read the kernel slot. Native disassembly shows a
40-byte component stack reservation and four eight-byte stores; its CALL
also pushes a return address. Final samples of the first two stages show
five changed user-canary words. The final stage preserves the already changed
512-byte user region on all 64 before/after comparisons. Canary word counts
are final samples; call, owner and comparison counters cover every trial.

All 64 user returns check CPL 3/CS `0x23`, the original RSP, user-slot value
and expected return value. Following entry checkpoints confirm restored user GS/CR3 for the first
63 returns; the last return leads to the unrecorded terminating entry.
Raw `syscalls=64` counts the studied round trips; the terminating reporting
entry is an additional actual SYSCALL. Deliberate wrong-slot/scratch-owner
observations are expected negatives, not hidden failures.

What it teaches: SYSCALL changes privilege and selectors while leaving other
entry state for software to establish. Calling ordinary compiled code too
early can put its return address and locals in user memory. SWAPGS changes
the virtual base, but the active page tables still determine the physical
owner reached. Entry compilation must preserve the separate GS, CR3 and stack
transitions. See the [lesson](../../../../../archive/lessons/syscall-entry-mixed-machine-state.md).

Scope: native C++/assembly, Clang 18.1.3, KVM API 12 on host Linux
`6.8.0-124-generic` #124-Ubuntu. No Linux guest entry, BPF verifier/JIT, custom
JIT or whole-image batch. The two roots deliberately map guest code/data and
stacks as user-accessible RWX; this is no isolation or admission result. The
flat ELF link emits one retained RWX LOAD-segment warning. No canonical
IR/BTF/image is copied. The fixture does not preserve every Linux syscall ABI
register, test user faults, emulate Linux KPTI, inject NMIs, exercise IST/private
BPF stacks or measure latency. These remain separate questions.

Raw: `results/px3-syscall-machine-handoff-20261010-01/` retains compressed
native guest ELF/flat binary, KVM host, build/disassembly and execution logs,
plus commands and summary. This README analyzes the run; neighboring
[measurements.csv](measurements.csv) commits all 197 records (20,625 bytes):
192 checkpoint observations, three component cells, guest verdict and host
count. Numeric fields are decimal. Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/syscall-machine-handoff/run.py --out results/<new-run>`.
