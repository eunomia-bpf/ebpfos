# Compacted XRSTOR headers changed MXCSR and missing-payload behavior

Question: does a compacted XRSTOR64 header change the memory needed for
selected absent state and the MXCSR effects, compared with standard format?
The [standard-format controls](../xrstor-fault-address/README.md) showed
that absent AVX selection still faulted on a missing mapped payload.
This experiment uses the same enabled components with a different header
format, and distinguishes MXCSR load, initialization and preservation.

Setup: one native Linux module in one four-vCPU, 512 MiB KVM guest; task
worker on CPU 1. Three layouts × seven prepared headers × three masks ×
eight trials = 504 calls. CPUID reports compaction support; supported mask
and XCR0 are 7 (x87/SSE/AVX). Enabled area is 832 bytes, AVX offset/size
576/256. Full source is at a page start with 832 bytes copied; shortened
sources have 576/640 bytes copied at offsets 3,520/3,456, ending at an
unmapped guard. All addresses are 64-byte aligned. Separate 4,096-byte
original/prepared/source buffers are small FPU state allocations, not
canonical kernel-image copies. `vmalloc_to_page()` confirms the mapped
source page and unmapped guard. All layouts map the complete header.

Let C denote the XCOMP_BV format bit, `1 << 63`:

| Variant | XSTATE_BV | XCOMP_BV | Meaning |
|---|---:|---|---|
| 0 | 0 | 0 | Standard format, absent state |
| 1 | 0 | C \| 3 | Compacted, x87/SSE layout bits; absent state |
| 2 | 0 | C \| 7 | Compacted, all layout bits; absent state |
| 3 | 7 | C \| 7 | Compacted, all state present |
| 4 | 4 | C \| 4 | Compacted, only AVX state present |
| 5 | 0 | C | Compacted, no layout bits or present state |
| 6 | 4 | C \| 3 | Invalid: present AVX missing from layout bitmap |

Reserved header bytes are zero. With only AVX as extended state, its
compacted data offset is still 576. This test does not measure compaction
across several extended components or supervisor state. Masks 2/4/7
select SSE, AVX or all three enabled components.

Each case holds preemption exclusion and Linux's
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` ownership scope. LDMXCSR
sets the original baseline to `0x5f80`; VMOVDQU loads four known YMM0
words; XSAVE64 mask 7 saves the original into zeroed aligned memory.
Original XSTATE_BV is 6 in every case. A prepared copy receives the header
above, distinct YMM0 low/high words at offsets 160/576 and MXCSR `0x3f80`.
Trial number is XORed into bits 48 and above of original/replacement words.
The source page starts filled with `0xa5`; only the indicated prefix is
copied. Unmapped payloads are never written by the prototype.

The IRQ-disabled assembly window captures CR2, full RAX/RDX/RSI, flags,
four YMM0 words and MXCSR around attempted XRSTOR64, then unconditionally
restores the original full mask-7 image before C resumes. Caller snapshots
precede FPU release. Linux's existing `EX_TYPE_FAULT=2` records the actual
exception vector in RAX and redirects IP. The retained module has exactly
one type-2 exception-table entry. Disassembly shows attempted XRSTOR64
at worker offset `0x3fb`, CR2 capture at `0x40d`, original restore at
`0x443`, and restored-state capture before the next C call. The worker
is joined before allocations are freed. Neither the module nor auditor
predicts fault priority or state atomicity; successful-state effects and
original restoration are independently checked.

Result: one initialization, 504 calls, **336 successes, 96 vector-14 page
faults, 72 vector-13 general-protection faults, zero check failures**.
Guest and runner exit 0. No failing build, retry or additional guest ran.

| Header variant, all masks/trials | Full source: successes / PF / GP | Both short sources: successes / PF / GP |
|---|---|---|
| 0: standard, absent | 24 / 0 / 0 | 16 / 32 / 0 |
| 1: compacted layout 3, absent | 24 / 0 / 0 | 48 / 0 / 0 |
| 2: compacted layout 7, absent | 24 / 0 / 0 | 48 / 0 / 0 |
| 3: compacted layout/state 7 | 24 / 0 / 0 | 16 / 32 / 0 |
| 4: compacted layout/state 4 | 24 / 0 / 0 | 16 / 32 / 0 |
| 5: compacted empty layout/state | 24 / 0 / 0 | 48 / 0 / 0 |
| 6: inconsistent compacted header | 0 / 0 / 24 | 0 / 0 / 48 |

Valid compacted zero-state variants 1/2/5 succeed in all 216 calls,
including all 144 shortened-buffer calls. Their selected absent AVX
initializes the high YMM0 words without requiring mapped AVX data here.
This holds even with AVX included in XCOMP_BV (variant 2). Its 32 shortened-
buffer AVX/full selections succeed where the standard absent-state
variant faults. Layout bits, state-presence bits and restore selection
therefore cannot be collapsed into one bitmap for memory reasoning.

Both variants with present AVX (3/4) fault in all 64 shortened-buffer
AVX/full selections; all 32 of their shortened SSE-only calls succeed.
Across all 96 page faults, CR2 equals source offset 831: 255/191 bytes
beyond the guard start. The inconsistent header faults with vector 13 in
all 72 calls, including 32 shortened-buffer AVX/full selections that
also lack a complete AVX payload. This establishes only the observed
fault class in these cases, not a universal exception-priority ordering.

MXCSR distinguishes format semantics with a non-default incoming value:

| Successful selection | Standard absent-state header | Valid compacted header |
|---|---|---|
| SSE or full; SSE absent | Load prepared `0x3f80` | Initialize `0x1f80` |
| SSE or full; SSE present | Not studied with this standard header | Load prepared `0x3f80` |
| AVX only | Load prepared `0x3f80` | Retain original `0x5f80` |

Compacted zero-state variants initialize MXCSR in 144 SSE/full successes
and retain it in 72 AVX-only successes. Variant 4 initializes MXCSR in
32 successful SSE/full selections despite present AVX. Variant 3 loads
MXCSR in all 32 successful SSE/full selections; both present-AVX variants
retain it in their eight successful AVX-only calls each. All 24 full-source
standard/compacted-zero-state pairs (variants 0/2) differ in MXCSR while
matching observed YMM0 results. Other successful selected YMM0 halves
load prepared words if present, initialize to zero if absent, or retain
original words if unselected.

All 168 faulting snapshots retain the original four YMM0 words and MXCSR
`0x5f80`. Every one of the 504 restored and caller snapshots matches those
four words and MXCSR. Other FPU registers and internal tracking state
were not measured; no full FPU-preservation or fault-atomicity guarantee
is established. Full RAX/RDX/RSI match inputs on success; faults replace
RAX with the actual 13/14 vector and retain RDX/RSI. Source pages and
canaries stay unchanged. CR2 is not restored: successful attempts and
GP faults retain incoming CR2, whereas PF records name the guard page.
Error codes and the processor's memory-access sequence were not captured.

Attempt/recovery flags match with IRQs disabled; flags after original-
restore setup are not measured. Full CR4 stays `0x350ef0`, XCR0 stays 7.
Task preemption count is 513; hardirq and page-fault-disable counts zero;
entry/return IRQs enabled; `irq_fpu_usable()` false within the owned scope.
No timer, NMI, user memory, ownership transfer, BPF verifier admission,
JIT or bootstrap handoff ran. No product compiler rule was introduced.

What it teaches: compacted format changes semantics as well as saved-data
layout. The [Intel compacted XRSTOR description, section 13.8.2](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=324)
describes format-specific MXCSR initialization/loading and absent-state
initialization even when the corresponding layout bit is clear. These
AMD/KVM observations show that standard-format memory and MXCSR effects
cannot be reused unchanged for compacted format. The measured success
on missing AVX data is bounded to these valid compacted headers; it is
not a universal minimum-buffer rule or physical Intel result. Existing
header and memory-span lessons are extended rather than duplicated.

Successful/PF/GP window medians: 275/1,140/4,150 ns. Minima:
260/1,090/4,080 ns; maxima: 900/2,540/25,500 ns. Windows include clocks,
CR2/register snapshots, attempted restore and original restoration;
they do not isolate instruction cycles or compare BPF execution costs.
Outlier causes were not traced. No build warning/error, guest WARNING/BUG,
clock-watchdog notice, archive recovery, truncation or missing case occurred.

Raw: `results/px3-xrstor-compacted-header-20261010-01/`, 15 gzip files,
15,431,362 bytes retained: executed prototype sources, module/disassembly,
console, complete guest logs, frozen source/headers, orchestrator and audit.
This file analyzes that sole run. Adjacent [measurements.csv](measurements.csv)
has **508 key rows, 389,749 bytes**: 504 cases, one setup, one result,
one CPU identity and one exit. Audit matches every exported field against
all 3,530 raw semantic records; maximum message is 323 characters.
Every compressed file passes its complete checksum.

Existing image read in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. No canonical IR, BTF or image copied;
no whole-image batch ran.

Reproduce from the repository root with a fresh raw path:

```sh
python3 experiments/proto/archive/native-abi/xrstor-compacted-header/run.py --out results/px3-xrstor-compacted-header-<new-run>
python3 experiments/proto/archive/native-abi/xrstor-compacted-header/analyze.py --out results/px3-xrstor-compacted-header-<new-run>
```
