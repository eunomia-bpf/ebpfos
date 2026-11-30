# Remote invalidation request versus completion

Question: after CPU 0 changes a mapping from page A to page B, can another CPU
still write A? Does a returned asynchronous invalidation request, a cleared
queue lock or an access that already sees B establish completion?

Setup: a native module owns one 4-KiB `vmap` address and two allocated pages.
A controller pinned to CPU 0 runs a pinned kernel thread on CPU 1, 2, then 3.
Each thread makes 64 trials at local page-fault counts 0 and 2. It warms the
A/RW translation with IRQs and preemption disabled. CPU 0 publishes B/RW
with `set_pte` plus `MFENCE`. The thread probes once before dispatch, then
again after `smp_call_function_single_async` returns, keeping IRQs disabled
through both. It then enables IRQs, waits for explicit callback acknowledgment,
and probes a third time. All three probes load eight bytes and store distinct
patterns; direct aliases identify the physical page changed. The callback
executes `INVLPG`, `MFENCE`, then release-publishes acknowledgment. Its queue
lock, actual interrupt context and context counters are recorded before that
acknowledgment. PTE changes affect only the owned address.

Result: two real four-vCPU x86 KVM runs completed with guest exit 0 and no
kernel warnings. The final setup delivered 384 trials / 1,152 load/store pairs:

| Point in final trial | Pairs | Read/write A | Read/write B | Callback acknowledged |
|---|---:|---:|---:|---|
| B PTE published, before request | 384 | 383 | 1 | No |
| Asynchronous request returned | 384 | 0 | 384 | No |
| Callback acknowledgment observed | 384 | 0 | 384 | Yes |

The single fresh pre-request observation is CPU 3, count 2. Its cause is
unestablished. Loads and stores agree on their destinations in this run;
the counters classify them independently. All post-acknowledgment stores
change B and preserve A's preceding value. All queue returns precede the
callback's acknowledgment. All 384 callbacks observe their CSD lock already
cleared and acknowledgment still pending before executing `INVLPG`. They
actually run in hard interrupt context with IRQs disabled. Probe/callback
preemption, RCU and page-fault counters have zero measured changes; all warm,
value, destination and timeout checks pass. IRQ-disabled waits are bounded
inline spins; no clock or other calls intervene between warming and the two
IRQ-disabled pre-acknowledgment probes.

The first run has 384 trials / 768 pairs: only the post-request and post-ack
probes, with clock calls in its IRQ-disabled wait. Both probes see/write B on
all trials, with the same pending-return and cleared-lock observations and
zero failures. The second setup separates publication from request dispatch
and removes those clock calls. It exposes old-page writes before dispatch;
these two changes do not isolate why the first setup missed retention.
After dispatch, B is already effective although the target has not executed
the callback. No trace identifies the hardware/KVM reason for that loss of
retention; this is not evidence that requesting an IPI invalidates native TLBs.

What it teaches: a published PTE can coexist with remote writes to its old
physical page. Conversely, a fresh access is not a completion acknowledgment.
Linux's async callback queue clears its lock before invoking the callback;
that flag also cannot establish that invalidation or callback work finished.
The compiler must preserve page-table publication, remote operation and
completion ordering as separate source effects. See the
[lesson](../../../../../archive/lessons/remote-tlb-request-completion.md).

Scope: native machine-operation/entry control, with both pages alive throughout.
No BPF program, verifier modification or JIT was built. It measures neither
freed-page reuse, uncompleted hardware store buffers, multi-address shootdowns,
NMI, other architectures nor operation latency, and proves no reclamation
protocol. The original PTE is restored and the target synchronously invalidates
after each trial before CSD reuse; the worker is joined and all four CPUs
invalidate before `vunmap`/page release. No whole-image batch ran.

Image reused in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty`, #63,
GCC 13.3 / GNU ld 2.42, PREEMPT_DYNAMIC/PREEMPT_RCU. Static C++ controller:
Clang 18.1.3. Module/controller builds have no warnings. Reproduce final setup:
`python3 experiments/proto/archive/native-abi/remote-tlb-completion/run.py --out results/<new-run>`.

Raw: `results/px3-remote-tlb-completion-20261010-01/` (first setup) and
`results/px3-remote-tlb-completion-20261010-02/` (final setup). This README
analyzes both; [measurements.csv](measurements.csv) commits their 16 records
(4,326 bytes), including six CPU/count cells, mapping metadata and verdict per
run. Empty early-probe fields in the first run mean unmeasured. Counters cover
all trials; word/PTE values are final samples. Raw retains compressed module,
controller, native disassembly/build and guest logs, commands and summaries;
the first setup's sources are additionally archived as `source.tar.gz`.
