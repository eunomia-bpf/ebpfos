# Async CPU-call record reuse versus callback completion

**Question.** Does an unlocked async CPU-call record, or completion of its next
use, establish that the old callback has finished writing its captured page?

**Setup.** One native module in a four-vCPU, 512 MiB Linux KVM guest. CPU 0
dispatches an old callback to CPU 1 using one `call_single_data_t` record.
The callback records its context and waits before storing to its own allocated
page. CPU 0 observes that the record's queue lock has cleared, replaces its
function and argument fields, and submits that same record to CPU 2. The new
callback writes a separate page and release-publishes its acknowledgment.
CPU 0 snapshots the old page and outstanding old invocation, releases the old
callback, then joins both CPUs synchronously before recycling any state.
The flag is observed, never reset to force submission success.

The deliberately insufficient protocol reuses the record while the old
callback is paused. The valid control releases and synchronously joins the
old callback before reusing the record. Each variant runs 64 times. Two pinned
target threads keep CPUs 1 and 2 in IRQ-enabled native execution, outside
polling idle, so callbacks arrive as actual hard interrupts. Both pages and
both callback implementations stay allocated throughout.

**Measured result.** All 128 pairs meet their stated contracts; all 256
callbacks report hard-IRQ context with interrupts disabled, on the intended
CPU. Every first and second async submission returns zero. Both callbacks
observe the queue flag unlocked at entry. No callback reports a timeout or
IRQ/preemption boundary change.

| Protocol | Pairs | Old callback active after new acknowledgment | Old page written after new acknowledgment |
|---|---:|---:|---:|
| Reuse after queue flag clears | 64 | 64 | 64 |
| Join old callback before reuse | 64 | 0 | 0 |

In all early-reuse cases the call record names the new function and payload
while the old invocation still holds its original argument. The old page
contains its initial pattern when the new callback acknowledges, then changes
to the old callback's pattern after release. The new page always receives
the new callback's pattern. Joined controls already contain the old callback's
final pattern before the second invocation completes. Guest exit is zero;
there is no guest warning, oops or RCU-stall report. Host modpost emitted a
missing `MODULE_DESCRIPTION()` warning, retained in the compressed build log.

**What it teaches.** The queue record and the invocation captured from it have
different lifetimes. The Linux dispatcher copies the function and argument
before unlocking an async record and invoking the callback. Changing that
record afterward does not change the active callback's captured page. A new
acknowledgment belongs to the new invocation; even acquire/release ordering
does not make it acknowledge the old invocation's future store.

The API documentation assigns serialization to the caller; this test uses
the early-reuse variant as a negative completion protocol, not as a replacement
implementation. A compiler/runtime must preserve the source's captured
function, argument and completion association. A queue flag cannot retire
their code or data. Synchronous joins in this fixture also exhaust callback
return paths, beyond the acknowledgments of page stores.

This native-only test invokes no BPF verifier or JIT. It changes no PTE, performs
no TLB invalidation and frees neither page prematurely. It establishes neither
minimum barriers for shootdown completion nor safe reclamation, a whole-call
replacement implementation, NMI behavior or BPF admission/performance.

**Identity and raw path.** Existing Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built October 3
23:25:12 UTC; GCC 13.3.0 / GNU ld 2.42; module GCC 13.3.0; QEMU 8.2.2,
`-enable-kvm -cpu host -smp 4`. The image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` and its prepared build
tools are read in place. Module headers/build source come from kernel commit
`b809cfaaf37b`, with the image's configuration and private generated headers.
No canonical IR, BTF or image is copied; only this module is built.

Raw: [results/px3-async-call-record-reuse-20261010-01/](../../../../../results/px3-async-call-record-reuse-20261010-01).
Compressed console, guest kernel log, module, disassembly, configuration and
source-header archive remain retained with exact build/KVM commands.
The adjacent [measurements.csv](measurements.csv) contains 130 data rows,
16,482 bytes: 128 cases, the final result and guest exit. This README analyzes
that single run; no other result directory was created.

Reproduce: `python3 experiments/proto/archive/native-abi/async-call-record-reuse/run.py --out
results/<new-run>`. No whole-image BPF batch is run.
[Lesson](../../../../../archive/lessons/async-csd-reuse-overlaps-callbacks.md);
[earlier remote-invalidation control](../remote-tlb-completion/analysis.md).
