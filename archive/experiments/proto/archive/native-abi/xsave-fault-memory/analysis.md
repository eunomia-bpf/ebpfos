# XSAVE64 alignment, selected state and faulting destination memory

Question: does a faulting XSAVE leave its mapped destination bytes untouched,
and what memory does a zero save mask still require?

Setup: a native module in one four-vCPU KVM guest, worker bound to CPU 1.
Four destination layouts × five masks × two upper-register patterns × eight
trials × task/hard-timer context give 640 calls and 320 pinned hard timers.
CPUID reports supported/enabled mask 7, an 832-byte enabled state area and
256-byte AVX state at offset 576. One 4,096-byte vmalloc page supplies the
mapped bytes; its guard page has no backing page. The layouts are the page
start, start + 1, end − 576 (legacy area/header mapped, AVX unmapped), and
the unmapped guard start. Before each attempt, every owned page byte is A5.

The task uses Linux's `kernel_fpu_begin_mask(KFPU_387 | KFPU_MXCSR)` and
holds two known words in XMM0. The timer only reads this caller-owned state;
it neither acquires a second FPU scope nor loads/restores FPU registers.
Its `irq_fpu_usable()` is false, as expected over the existing scope. This
controlled sampler is not a general interrupt-side FPU API. Before/after
and returned-caller XMM0 snapshots check preservation. No diagnostic image
is passed to XRSTOR: A5 remains in reserved/header fields, so these images
are intentionally unsuitable for restoration.

Within an IRQ-disabled assembly window, XSAVE64 uses the attempted low
EDX:EAX mask and RSI address. Mode 0 clears upper RAX/RDX halves; mode 1
sets them to `decafbad`/`87654321`, preserving the low operands. Linux's
existing `EX_TYPE_FAULT=2` continuation returns the actual vector in RAX.
Full registers and flags are captured before C resumes. CR4 and XCR0 are
read before/after; a changed-byte bitmap covers the complete owned page.
The raw log retains all eight bitmap chunks per case, independently checked
against exported region counts and first/last changed positions.

Result, one actual KVM initialization, guest exit 0:

| Destination | Masks | Calls | Result / changed mapped bytes per call |
|---|---|---:|---|
| Aligned page start | 0 / 1 / 3 / 7 / `bit63 \| 7` | 160 | Success / 0 / 153 / 417 / 673 / 673 |
| Misaligned start + 1 | All five | 160 | General protection (13) / 0 |
| End − 576 | 0 / 1 / 3 | 96 | Success / 0 / 153 / 417 |
| End − 576 | 7 / `bit63 \| 7` | 64 | Page fault (14) / 0 |
| Unmapped guard start | All five | 160 | Page fault (14) / 0 |

There are 256 successes, 160 general-protection recoveries and 224 page-fault
recoveries. **All 384 faults left the measured mapped bytes unchanged.** This
bounded AMD/KVM observation does not prove atomicity or memory rollback on
other faults or implementations. Conversely, all 32 zero-mask unmapped
calls faulted, despite zero-mask mapped calls changing no bytes. All 32
zero-mask misaligned calls also faulted. In successful saves, only one
XSTATE_BV byte changes in the header; unselected header bits remain A5.
The reserved-high-bit mask produces the same measured changes and faults as 7.
All 320 clean/dirty parent pairs agree on status and measured memory.

Every known XMM0 word survives before/after and caller snapshots; successful
SSE saves contain both known words in all 128 applicable calls. Full input
RAX/RDX/RSI survive success; recovery changes RAX to the vector and preserves
RDX/RSI. Full CR4 and XCR0, flags, CPU/context and timeout checks pass, with
zero semantic failures. Task preemption count is 513; hard counts are 66,049
(190 calls) or 66,050 (130). Entry/return counts agree, hard-IRQ mask is
65,536, window IRQs are disabled, and page-fault-disable counts remain zero.
Other FPU registers, exception error codes and fault addresses were not
captured. One `clocksource: Watchdog remote CPU 1 read timed out` notice is
retained in raw and CSV; its cause was not traced. No guest WARNING/BUG,
transport recovery or timeout occurred.

What it teaches: an empty requested-state mask does not authorize omitting
memory access, address alignment or faults. XSAVE's selected state comes
from mask ∩ XCR0; this differs from XSETBV's validity checks. A zero mask
still accesses the existing XSTATE_BV header. The
[Intel XSAVE reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=612)
describes header updates, 64-byte alignment, ignored upper parent halves,
selected state and exception conditions. Preserve these effects and the
source's FPU ownership protocol in compilation and bootstrap. The measured
absence of partial writes supplies no general all-or-nothing guarantee.
No BPF program, verifier admission, JIT, boot handoff, NMI protocol or
full FPU-state restoration ran.

Task/hard successful-window medians are 90/90 ns, general-protection medians
4,600/4,920 ns and page-fault medians 1,035/1,175 ns. Maximum operation is
110,110 ns; largest timer wait is 604,180 ns including the requested
500,000 ns delay. Windows include snapshots and clocks; these are virtual
instrumented observations, not isolated instruction cycles or a compiled
versus native comparison. Outlier causes were not traced.

The first attempt failed in host compilation before KVM: `vmalloc_to_page()`
was implicitly declared because the probe omitted `linux/mm.h`. That header
contains its declaration in frozen Linux `b809cfaaf37b`. Adding the direct
include allowed the subsequent build/run. The original executed sources,
compiler error and runner traceback remain compressed; the CSV retains the
literal build diagnostic and failed command separately from guest results.

Raw: `results/px3-xsave-fault-memory-20261010-01/` (host build only, six
compressed files) and `results/px3-xsave-fault-memory-20261010-02/` (successful
KVM, 13 compressed files), retained. This analysis covers both;
[measurements.csv](measurements.csv) has 647 key rows, 320,576 bytes: two
host-failure rows and 645 rows from the successful run. The successful audit
matches all 3,202 semantic records and 5,120 bitmap records, maximum message
331 characters. Both raw sets pass complete gzip checksums.

The existing image was read in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63 SMP PREEMPT_DYNAMIC,
2026-10-03 23:25:12 UTC. Frozen headers/source `b809cfaaf37b`; GCC 13.3.0,
image GNU ld 2.42; QEMU 8.2.2, `-enable-kvm -cpu host -smp 4`, AMD EPYC 7R12;
host Linux `6.8.0-124-generic`. Source archives retain x86 FPU/recovery code,
`mm/vmalloc.c` and the declaration header. No canonical IR, BTF or image
copied; no whole-image batch ran.

Reproduce the repaired probe from the repository root with a fresh results path:

```sh
python3 archive/experiments/proto/archive/native-abi/xsave-fault-memory/run.py --out results/px3-xsave-fault-memory-<new-run>
python3 archive/experiments/proto/archive/native-abi/xsave-fault-memory/analyze.py --out results/px3-xsave-fault-memory-<new-run>
```
