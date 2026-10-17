# XRSTOR64 reported the last AVX byte at three unmapped boundaries

Question: where does a page fault appear in CR2 as the mapped XRSTOR64
source boundary moves through the saved-state header and AVX area, and
what happens to the four observed YMM0 words and MXCSR before recovery?
The [preceding prototype](../xrstor-selected-footprint/README.md) established
faults on selected absent AVX state but did not capture the fault address.

Setup: one native Linux module in one four-vCPU, 512 MiB KVM guest, worker
bound to CPU 1. Seven layouts × three prepared headers × three masks ×
eight trials = 504 attempts. CPUID supported mask and XCR0 are 7
(x87/SSE/AVX); enabled area 832 bytes, AVX offset/size 576/256 bytes.
Three 4,096-byte allocations hold the original state, prepared state and
source page. `vmalloc_to_page()` confirms a backing source page and an
unmapped guard. All source addresses are 64-byte aligned.

| Layout | Mapped prefix | Source offset within page | Meaning |
|---|---:|---:|---|
| 0 | 832 | 0 | Complete control inside the page |
| 1 | 0 | 4,096 | Source starts in the guard |
| 2 | 512 | 3,584 | Legacy region mapped; header starts in guard |
| 3 | 576 | 3,520 | Header mapped; AVX begins in guard |
| 4 | 640 | 3,456 | First 64 AVX bytes mapped |
| 5 | 768 | 3,328 | First 192 AVX bytes mapped |
| 6 | 832 | 3,264 | Complete area ends exactly at guard |

Prepared XSTATE_BV values are 0, 3 and 7; XCOMP_BV and reserved header
bytes are zero. Masks are 2 (SSE), 4 (AVX) and 7 (all enabled components).
For layouts 1 and 2, the header values are only preparation labels:
no header bytes are copied into mapped source memory. Those cases do not
establish which header value the processor consumed.

Each case holds preemption exclusion and Linux's
`kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` scope. VMOVDQU loads four
known YMM0 words; full-mask XSAVE64 saves the original in zeroed aligned
memory. Original XSTATE_BV is 6 in every case. The prepared copy gets
distinct low/high words at offsets 160/576 and MXCSR `0x3f80`, versus
original `0x1f80`. Trial number is XORed into bits 48 and above of each
original/replacement word. The source page is filled with `0xa5`; only
the selected prefix is copied. These are small FPU-state buffers, not
canonical kernel-image copies.

The IRQ-disabled assembly window captures CR2 before the attempt and
immediately after the success or exception-table continuation, before
any ordinary C call. It snapshots full RAX/RDX/RSI, attempt flags, four
YMM0 words and MXCSR, then unconditionally restores the full original
mask-7 image and snapshots restored state. Caller snapshots precede FPU
release. The worker is joined before allocations are freed. Existing
Linux `EX_TYPE_FAULT=2` supplies vector 14 in RAX and redirects IP; the
retained native module has exactly one type-2 exception-table entry.
Disassembly places attempted XRSTOR64 at worker offset `0x3e4`, CR2 read
at `0x3f6`, original restore at `0x42c`, and restored snapshots before the
next C call. Frozen `arch/x86/mm/fault.c` reads CR2 on the legacy page-fault
entry and passes the address to exception recovery; `extable.c` writes
RAX and redirects IP. No kernel recovery code was modified.

Result: one initialization completed 504 calls, 216 successes and 288
vector-14 page-fault recoveries, zero value/flag/context check failures.
Guest exit and runner exit are 0. The module deliberately makes no
prediction about exact fault offsets or state changes after a fault;
those are observations. The auditor independently checks raw/CSV
agreement, coverage, successful-state semantics and original restoration.

| Layout / selection, all prepared headers | Successes | Page faults | CR2 minus source on fault | CR2 minus guard start |
|---|---:|---:|---:|---:|
| Complete control, all masks | 72 | 0 | — | — |
| Unmapped source, all masks | 0 | 72 | 0 | 0 |
| 512-byte prefix, all masks | 0 | 72 | 512 | 0 |
| 576-byte prefix, SSE | 24 | 0 | — | — |
| 576-byte prefix, AVX / full | 0 | 48 | 831 | 255 |
| 640-byte prefix, SSE | 24 | 0 | — | — |
| 640-byte prefix, AVX / full | 0 | 48 | 831 | 191 |
| 768-byte prefix, SSE | 24 | 0 | — | — |
| 768-byte prefix, AVX / full | 0 | 48 | 831 | 63 |
| Complete area ending at guard, all masks | 72 | 0 | — | — |

All 144 selected-AVX faults in layouts 3–5 report source offset 831,
which equals AVX offset 576 + size 256 − 1. Header values 0/3/7 and
masks 4/7 yield the same recorded address. This includes 96 faults with
AVX marked absent. The guard boundary itself is at source offsets
576/640/768, so CR2 is not the first unmapped byte in those cases.
Complete mapped controls succeed in all 144 calls; 64 selected absent-
AVX calls zero both high YMM0 words despite nonzero prepared bytes.

All 288 faulting snapshots retain the original four YMM0 words and
MXCSR `0x1f80` here. All 504 original-restored and caller snapshots match
those four words and MXCSR. Other FPU registers and internal tracking
state are not measured. No fault-atomicity, transaction, rollback or
universal access-order guarantee follows. CR2 reports an exception
address, not a trace of processor memory accesses; the mechanism selecting
that address, error codes and hardware access sequence were not traced.

CR2 is not restored by the prototype. Four fault cases change its
previous value; the others repeat an address already present. All 216
successful attempts retain their incoming CR2, and 144 of these retain
an address in this probe's unmapped guard from an earlier fault. A nonzero
or in-range CR2 alone therefore does not indicate that the latest attempt
faulted: the recorded fault marker/vector supplies that distinction.

Full RAX/RDX/RSI equal their inputs on success; faults replace RAX with
14 and retain RDX/RSI. All 504 source-page/canary comparisons find no
changes. Successful selected YMM0 halves load prepared words when the
header marks them present, initialize to zero when absent, or retain
original words when unselected. All successful masks load MXCSR `0x3f80`.
Attempt/recovery flags match with IRQs disabled. Flags after original-
restore setup are not measured. Full CR4 stays `0x350ef0`; XCR0 stays 7.
Task preemption count is 513, hardirq and page-fault-disable counts zero,
entry/return IRQs enabled, and `irq_fpu_usable()` false in the owned scope.
No timer, NMI, user memory, compacted format, FPU ownership transfer,
BPF verifier admission, JIT or bootstrap handoff ran.

What it teaches: register effects, permitted memory span and reported
fault address are separate parts of machine-operation semantics. The
[Intel memory-access description, section 13.13](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=329)
permits accesses to any byte of the components on which an execution
operates. This AMD/KVM control measures an exception address at the end
of the selected AVX area even when its saved-state bit is absent. It
cannot establish physical Intel behavior, a complete access trace or
that every processor checks the same endpoints. Compiler exception
handling must preserve the actual fault address and status rather than
synthesizing the first unmapped byte. No product rule was introduced.

Successful/fault window medians are 270/1,190 ns; minima 260/1,050 ns;
maxima 620/85,660 ns. Windows include clocks, CR2/register snapshots,
attempted restore and original restoration. They are not instruction
cycles or native/BPF cost comparisons. Outlier causes were not traced.
No build warning/error, guest WARNING/BUG, clock-watchdog notice,
transport recovery, archive truncation or missing case record occurred.

Raw: `results/px3-xrstor-fault-address-20261010-01/`, 15 gzip files,
15,428,693 bytes retained, including executed sources, module/disassembly,
console, complete guest logs, frozen headers/source, orchestrator and audit.
This file analyzes that sole run. Adjacent [measurements.csv](measurements.csv)
has **508 key rows, 388,516 bytes**: 504 cases, one setup, one result,
one CPU identity and one exit. Audit matches every exported field against
all 3,530 raw semantic records; maximum message is 300 characters.
Every compressed file passes its complete checksum.

Existing kernel image read in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. No canonical IR, BTF or image copied;
no whole-image batch ran.

Reproduce from the repository root with a fresh raw path:

```sh
python3 experiments/proto/archive/native-abi/xrstor-fault-address/run.py --out results/px3-xrstor-fault-address-<new-run>
python3 experiments/proto/archive/native-abi/xrstor-fault-address/analyze.py --out results/px3-xrstor-fault-address-<new-run>
```
