# An interrupted SMAP access window does not become the callback's state

The [native access-flag control](../../experiments/proto/interrupt-smap-access-flag/README.md)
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
[CSV](../../experiments/proto/interrupt-smap-access-flag/measurements.csv)
retains each case, setup/result and the clock-watchdog notice; the README
analyzes the compressed raw directory.

The [Intel STAC/CLAC reference](https://cdrdv2-public.intel.com/789581/325383-sdm-vol-2abcd.pdf)
explains AC's role in overriding SMAP for explicit supervisor accesses to
user pages. The image-revision
[entry assembly](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/entry/entry_64.S)
executes `ASM_CLAC` before calling C. Its
[SMAP macros](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/include/asm/smap.h)
select CLAC when SMAP is supported. That source explains the measurements;
this fixture does not trace individual entry/return instructions or establish
which instruction first changes the live flag.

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

Related: [saved direction flag at interrupt entry](interrupt-direction-flag-versus-saved-frame.md),
[SMAP before exception fixup](smap-before-exception-fixup.md).
