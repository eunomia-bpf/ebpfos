# XRSTOR64 header validation, selected state and initialization

Question: how does XRSTOR distinguish loading saved state from initializing
absent state, and which checks still apply with a zero restore mask?

Setup: one native task-side probe in a four-vCPU, 512 MiB KVM guest, worker
bound to CPU 1. Eight image variants × seven masks × two upper-register
patterns × eight trials give 896 calls. CPUID's supported mask and XCR0 are
7 (x87/SSE/AVX); enabled state area is 832 bytes. Two page-aligned, mapped
4,096-byte buffers hold the original image and attempted image. No timer,
user memory, unmapped input or compacted-format restore is exercised.

Each case acquires Linux's `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)`,
loads two known XMM0 words and performs full-mask XSAVE64 into a zeroed
original image. Its XSTATE_BV is 2 in every case. A separate copied image
gets two different XMM0 words, MXCSR `0x3f80` (original `0x1f80`), and the
header changes below. These are small FPU-state buffers, not kernel images
or canonical-input copies. The source FPU scope stays held until the original
state has been restored; there is no nested ownership acquisition.

| Variant | XSTATE_BV | XCOMP_BV | Header bytes 16–23 | MXCSR |
|---|---|---|---|---|
| 0 | 7 | 0 | 0 | `0x3f80` |
| 1 | 0 | 0 | 0 | `0x3f80` |
| 2 | `bit63 \| 7` | 0 | 0 | `0x3f80` |
| 3 | 7 | 1 | 0 | `0x3f80` |
| 4 | 7 | 0 | 1 | `0x3f80` |
| 5 | 15 (includes disabled bit 3) | 0 | 0 | `0x3f80` |
| 6 | 7 | 0 | 0 | `0x80003f80` |
| 7 | 0 | 0 | 0 | `0x80003f80` |

Masks are 0, 1, 2, 4, 3, 7 and `bit63 | 7`. Mode 0 zeros upper RAX/RDX;
mode 1 fills them with `decafbad`/`87654321` without changing low EDX:EAX.
The assembly window disables IRQs, attempts one XRSTOR64 through RSI,
captures full RAX/RDX/RSI, flags, XMM0 and MXCSR, then restores full original
mask 7 with a second XRSTOR64 before any ordinary C continuation. Linux's
existing `EX_TYPE_FAULT=2` redirects fault recovery and places the exception
vector in RAX. The actual module has one type-2 exception-table record;
retained disassembly shows input moves, attempted-state snapshots and
unconditional restoration before the subsequent C call. Original/restored
and returned-caller snapshots check both XMM0 words and MXCSR. Full-page
source comparison checks that the attempted image remains unchanged.

Result: one actual KVM initialization, guest exit 0, 288 successes and 608
vector-13 (general-protection) recoveries, zero semantic failures.
Variants 0 and 1 succeed in all 224 calls. In each variant, masks selecting
SSE restore XMM0 in 64 calls: variant 0 loads the image's two different
words; variant 1 instead zeros both words despite nonzero image contents.
The remaining 48 calls in each keep original XMM0. All 160 successful SSE
or AVX selections across these two variants load MXCSR `0x3f80`, including
32 AVX-only calls that keep original low XMM0.

All 448 malformed-header attempts (variants 2–5) fault at every mask,
including 64 zero-mask calls. A supported-bit subset in the instruction
mask therefore cannot remove header validity. Both invalid-MXCSR variants
succeed in 64 mask-0/mask-1 calls but fault in all 160 SSE/AVX selections.
This includes 32 AVX-only attempts, and 80 attempts with XSTATE_BV zero;
selected absent state still requires a valid memory MXCSR in this standard
format. Instruction mask `bit63 | 7` matches measured mask-7 outcomes in
all 128 pairs; ignored upper-parent patterns match in all 448 pairs.

All 608 failures retained original observed XMM0 and MXCSR. This bounded
observation supplies no general atomicity, rollback or other-register
preservation claim. In every call, restored and returned-caller XMM0
match the two original words, and restored MXCSR is `0x1f80`. The two words
and MXCSR are the observed restoration scope, although the restoring
instruction requests all three enabled state components. Other FPU
registers, internal tracking state, exception error codes and fault addresses
were not captured. Images remain unchanged in all 896 full-page checks.

Successful attempts preserve complete input RAX/RDX/RSI; all recoveries
replace RAX with 13 and preserve RDX/RSI. Attempt/recovery flags match in every case; flags after the restoring
instruction setup are not measured. Full CR4 remains `0x350ef0`, XCR0 remains 7. Actual task
preemption count is 513 before/after; hardirq count is zero, entry/return
IRQs enabled, window IRQs disabled, and page-fault-disable count zero.
`irq_fpu_usable()` is false within the owned FPU scope. No hard-interrupt
API, ownership transfer, NMI, BPF program, verifier admission, JIT or
bootstrap handoff ran. No build error/warning, guest WARNING/BUG,
clock-watchdog notice, transport recovery or timeout occurred.

What it teaches: selection determines whether a component is left alone,
loaded or initialized. Header validity is a separate condition. Standard
XRSTOR's MXCSR access also follows SSE/AVX selection rather than simply the
image's in-use SSE bit. The
[Intel XRSTOR reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=604)
describes these cases, mask ∩ XCR0, low register-half inputs and header/
MXCSR faults. Compiler and bootstrap handling must preserve those source
semantics and the FPU ownership scope. A valid pointer and empty requested
mask do not make malformed header memory acceptable. The measured retained
registers after these faults do not establish a transactional restore API.

Successful/fault window medians are 290/4,420 ns, minima 240/4,290 ns and
maxima 440/92,540 ns. The windows include attempted and original restores,
register snapshots and clocks; they do not isolate instruction cycles or
compare native execution with compiled BPF. Virtualization and outlier
causes were not traced.

Raw: `results/px3-xrstor-header-selection-20261010-01/`, 13 compressed files
retained. This file is its analysis; adjacent [measurements.csv](measurements.csv)
has 900 key rows, 471,108 bytes. Independent audit matches every exported
field against all 4,482 raw semantic records; maximum message is 334
characters. Every raw gzip passes its complete checksum. Existing image
read in place at `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. Raw source archive includes x86 FPU and
exception recovery code. No canonical IR, BTF or image copied;
no whole-image batch ran.

Reproduce from the repository root with a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/xrstor-header-selection/run.py --out results/px3-xrstor-header-selection-<new-run>
python3 archive/experiments/proto/archive/native-abi/xrstor-header-selection/analyze.py --out results/px3-xrstor-header-selection-<new-run>
```
