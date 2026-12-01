# An interrupted SMAP access window does not become the callback's state

An interrupt's saved access flag describes what to restore to the caller, while the callback runs with separately normalized live flags. Using either as the other would propagate an interrupted user-access window into unrelated work or lose that window on return.

## What happened

On 2026-10-10, [88f886f9](https://github.com/eunomia-bpf/ebpfos/commit/88f886f937c5ee595afa1cbf7df67d4b00c78fd6) published this native four-vCPU KVM control. The tested Linux #63 image was built with GCC 13.3/ld 2.42; QEMU was 8.2.2. Eleven compressed raw files and a 133-row/19,376-byte CSV retain the run; no compiler/verifier/JIT or compiled component ran. [Identity and data](../../experiments/proto/archive/native-abi/interrupt-smap-access-flag/analysis.md).

The [native access-flag control](../../experiments/proto/archive/native-abi/interrupt-smap-access-flag/analysis.md)
sets or leaves clear the x86 AC bit in a bounded assembly window while a
pinned hard timer is armed. CR4.SMAP is enabled. No worker C call occurs
with AC set; assembly always closes its window before resuming C.

Raw `results/px3-interrupt-smap-access-flag-20261010-01/` contains **128
actual hard interrupts**, 64 per mode. Every set-mode saved frame retains
AC=1 while the callback's live AC is zero before and after its body. Return
restores AC=1 in all 64 set-mode cases. Clear-mode frames and returns stay
clear. The callback completes all eight-word checksums, 128 matching
checksums covering 1,024 native kernel-word reads in total. SMAP remains enabled, all context checks
pass and the guest exits zero. The neighboring
[CSV](../../experiments/proto/archive/native-abi/interrupt-smap-access-flag/measurements.csv)
retains each case, setup/result and the clock-watchdog notice; the README
analyzes the compressed raw directory.

## Root cause

Saved return state and current execution state serve different purposes. The measured saved/live/resumed values show their distinction; the source below explains it without an instruction-by-instruction trace.

The [Intel STAC/CLAC reference](https://cdrdv2-public.intel.com/789581/325383-sdm-vol-2abcd.pdf)
explains AC's role in overriding SMAP for explicit supervisor accesses to
user pages. The image-revision
[entry assembly](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/entry/entry_64.S)
executes `ASM_CLAC` before calling C. Its
[SMAP macros](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/smap.h)
select CLAC when SMAP is supported. That source explains the measurements;
this fixture does not trace individual entry/return instructions or establish
which instruction first changes the live flag.

## Options and trade-offs

Preserving live normalization and saved return state separately costs faithful entry/return compilation and explicit state transport. Propagating saved AC into callback work is simpler but changes its access state; retaining only cleared live AC loses the caller's window. A generic machine KOperation must preserve the actual state transition under [Design P1/P2/P4](../../docs/design.md), while stock memory checks still need valid pointer/bounds/lifetime/write authority. The kernel-only checksum measures none of those user-memory permissions. Entry/runtime performance of compiled alternatives remains unmeasured.

Compiler consequence: current access state and the interrupted frame's
saved state have different roles. Treating the saved AC bit as the callback's
active override would propagate the interrupted access window into unrelated
C work. Keeping only the callback's cleared state would instead lose the
caller's window at return. Compiled hardware entry and its KOperations must
preserve the normalization and return restoration, with access state distinct
from IRQ state. This adds no verifier rule or runtime admission test.

The checksum uses only kernel storage. No user-page access, user-copy helper,
permission fault or pointer-authority experiment ran. The architecture's
SMAP override therefore supplies context for the observed flag distinction,
not a measured user-memory permission result. AC=1 cannot supply a valid
pointer, bounds, lifetime, ordinary page write permission or field authority.
No syscall entry, NMI nesting, compiler lowering, stock BPF admission or JIT
was exercised. These observations are a small native control, not a general
entry-state or access-safety proof.

Clear/set wait medians are 535.905/536.050 µs, including a requested 500 µs
timer. A pre-setup clock-watchdog timeout and waits up to 11.272 ms remain
recorded. No build warning or guest BUG/WARNING was found. No isolated
instruction cost or end-state performance follows from those guest timings.

## Decision and rule location

[Design hardware entry and KOperations](../../docs/design.md) owns preservation of live entry state and saved return state; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded native versus compiled evidence. The [prototype analysis](../../experiments/proto/archive/native-abi/interrupt-smap-access-flag/analysis.md) retains the observation without adding a verifier rule or adopting a compiler lowering.

## Notice it early

Record flags before entry, in the saved frame, live around callback work and after return. Keep access state distinct from IRQ state: this CSV's `*_irq` fields are IF bits, with one meaning enabled. Close the assembly AC window before C resumes and join the timer before reusing its observation storage, as this control did. Tested kernel-word reads supply no user-access permission result.

## Related lessons

[Saved direction flag at interrupt entry](interrupt-direction-flag-versus-saved-frame.md),
[SMAP before exception fixup](../../docs/dev/lessons/smap-before-exception-fixup.md).
