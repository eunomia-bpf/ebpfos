# Selected absent AVX state still faulted on the shortened XRSTOR source

Question: can XRSTOR64 initialize a selected state component marked absent
without a mapping for that component's saved-state area? This follows the
[fully mapped header control](../../../../../archive/experiments/proto/archive/native-abi/xrstor-header-selection/README.md), which
measured initialization but could not determine the necessary mappings.

Setup: one native Linux task-side module in one four-vCPU, 512 MiB KVM
guest. Worker CPU 1; three layouts × three headers × five masks × eight
trials = 360 attempts per initialization. CPUID supported mask and XCR0
are 7 (x87/SSE/AVX), enabled area 832 bytes, AVX offset/size 576/256 bytes.
All addresses are 64-byte aligned. Three independent 4,096-byte allocations
hold the original state, prepared state and source page. The source page
has a backing page; `vmalloc_to_page()` confirms its guard is unmapped.
These are small state buffers, not canonical kernel-image copies.

| Layout | Source offset within allocation | Copied bytes | Missing mapping |
|---|---:|---:|---|
| 0: complete | 0 | 832 | None within enabled state area |
| 1: shortened | 3,520 | 576 | AVX area begins at the unmapped guard |
| 2: unmapped | 4,096 | 0 | Source begins in the guard |

Prepared standard-format XSTATE_BV values are 0, 3 and 7; XCOMP_BV and
reserved header bytes are zero. Masks are 0, 1, 2, 4 and 7. In layout 2,
header values are only preparation labels: no header is copied to the
unmapped source. That layout cannot establish which header the CPU read.

Each case acquires Linux's `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)`
within preemption exclusion. Explicit VMOVDQU loads four known YMM0 words;
XSAVE64 with mask 7 saves the original into zeroed, mapped, aligned memory.
Original XSTATE_BV is 6 in every case. The copied prepared image gets
MXCSR `0x3f80` (original `0x1f80`), distinct low YMM0 words at offset 160
and distinct high words at offset 576. Trial number is XORed into bits
48 and above of both original and replacement words. The source page is
filled with `0xa5`, then the appropriate prefix is copied into it.

An IRQ-disabled assembly window captures YMM0/MXCSR, attempts XRSTOR64
through RSI, and snapshots the instruction's registers, flags and observed
FPU state. Linux's existing `EX_TYPE_FAULT=2` redirects recovery and writes
the exception vector to RAX. Assembly then restores the original image
with full mask 7 before ordinary C continuation and snapshots restoration.
The native module has exactly one type-2 exception-table entry. Retained
disassembly shows the attempted instruction at worker offset `0x3f9`,
attempted-state capture, unconditional restore at `0x436`, and restored
snapshots before the next C call to `ktime_get`. A caller snapshot precedes
FPU release. Source-page comparison covers all copied bytes and canaries.
The worker is joined before allocations are freed, including failed loads.

Result: the expected no-fault condition was wrong. The module predicts
layout-1 faults only when both mask and header contain AVX. It actually
faulted whenever layout 1 selected AVX, independently of the header.
The executed C source and runner remain unchanged. The analysis auditor
was revised to validate that negative result, retaining the original
auditor in `executed-sources.tar.gz`; it does not turn the original
module's failures into successes.

One BusyBox `insmod` command produced two distinct SETUP/RESULT pairs
with changed allocations and separate complete case sequences. Each
initialization reported 360 cases, 192 successes, 168 vector-14 page-fault
recoveries and 32 prediction failures. Total: **720 attempts, 384 successes,
336 page faults, 64 prediction failures**. The guest reports `PX3_EXIT=1`;
the runner exits 1 with `RuntimeError: guest failed; see linux-console.log.gz`.
Raw retains the complete failure trace. This recurrence matches the
[existing loader-retry lesson](../../../../../archive/lessons/busybox-insmod-retries-failed-module-init.md);
the actual loader syscalls were not traced. The records are two module
initializations in one guest, not two guests or an intended replication.

| Layout and selection, both initializations | Successes | Page faults | Prediction failures |
|---|---:|---:|---:|
| Complete, all headers/masks | 240 | 0 | 0 |
| Shortened, masks 0/1/2, all headers | 144 | 0 | 0 |
| Shortened, masks 4/7, header 7 | 0 | 32 | 0 |
| Shortened, masks 4/7, headers 0/3 (AVX absent) | 0 | 64 | 64 |
| Unmapped, all prepared labels/masks | 0 | 240 | 0 |

All 64 absent-AVX selections in the complete layout initialized the high
YMM0 words to zero despite nonzero prepared contents. Their shortened
counterparts all faulted. Other successful selections either load the
prepared words, initialize absent words or leave unselected words unchanged.
Successful SSE/AVX selection loads MXCSR `0x3f80`; other masks retain
`0x1f80`. The completely unmapped source faults in all 240 calls, including
48 with zero mask. Thus selecting nothing still did not remove all memory
requirements in this setup.

All 336 faults retained the four observed original YMM0 words and MXCSR
here. This bounded observation supplies no general fault atomicity or
rollback guarantee. All 720 restores and caller snapshots match all four
original words and MXCSR `0x1f80`. Other FPU registers, internal tracking
state, CR2/fault address and error codes were not captured. The precise
fault location and processor access sequence remain untraced.

Full RAX/RDX/RSI equal inputs on success; recovery replaces RAX with 14
and retains RDX/RSI. Source pages remain unchanged in all 720 comparisons.
Attempt/recovery flags match, with IRQs disabled; flags after original-
restore setup are not measured. Full CR4 stays `0x350ef0`, XCR0 stays 7.
Task preemption count is 513; hardirq count and page-fault-disable count
are zero. Entry/return IRQs are enabled; `irq_fpu_usable()` is false within
the already-owned FPU scope. All context and flag errors are zero.
The 64 value errors are solely fault-prediction mismatches. No timer,
NMI, user memory, compacted-format XRSTOR, ownership transfer, BPF program,
verifier admission, JIT or bootstrap handoff ran.

What it teaches: absence in a header can select initialization without
proving that selected memory need not be mapped. The
[Intel standard XRSTOR description, section 13.8.1](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=323)
describes selected absent-state initialization; its
[memory-access section 13.13](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=329)
allows accesses to any byte of components on which an execution operates.
The initial prediction inferred a smaller footprint from register-effect
pseudocode. That inference is falsified by this AMD/KVM measurement;
no physical Intel result or universal fault-footprint claim is made.
Compiler memory reasoning must account for permitted accesses separately
from which saved values influence the result. No product rule was added.

Successful/fault window medians are 280/1,120 ns; minima 240/1,030 ns;
maxima 390/91,560 ns. Windows include clocks, snapshots, attempted restore
and original restoration, not isolated instruction cycles or a BPF cost
comparison. One clocksource watchdog remote-CPU-1 timeout appeared at
1.745404 seconds, before setup at 1.892413; the second setup is at 1.998628.
Its cause and timing outlier causes were not traced. No build warning/error,
guest WARNING/BUG, log loss, archive recovery or transport truncation occurred.

Raw: `results/px3-xrstor-selected-footprint-20261010-01/`, 15 gzip files
retained (about 15.4 MB), including module/disassembly, console, guest logs,
frozen source/headers, executed prototype sources, failure trace and audit.
This file is the analysis of that sole run. Adjacent
[measurements.csv](measurements.csv) has **728 key rows, 528,360 bytes**:
720 cases, two setups, two results, one CPU identity, one notice, one exit
and one runner error. Audit checks full coverage by initialization and
matches every exported field against all 4,324 raw semantic records;
maximum record is 299 characters. All 15 gzip checksums pass.

Existing image read in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. No canonical IR, BTF or kernel image copied;
no whole-image batch ran.

To reproduce the hypothesis with a fresh results path, the runner is
expected to return failure on this setup; audit independently afterward:

```sh
python3 experiments/proto/archive/native-abi/xrstor-selected-footprint/run.py --out results/px3-xrstor-selected-footprint-<new-run>
python3 experiments/proto/archive/native-abi/xrstor-selected-footprint/analyze.py --out results/px3-xrstor-selected-footprint-<new-run>
```
