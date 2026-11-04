# Initialization-selected calls and existing counter arithmetic

The new dispatch measurement is
`results/proto-boot-selected-dispatch-20261011-02/`. Exact fixture/controller
sources, commands, BPF IR/object/disassembly, native disassembly, separate
native/compiled serial archives, fifteen verifier streams and all cycle
samples remain compressed. Both controller exits are zero. LLVM/Clang 18.1.3,
BPF v3; KVM, four CPUs, 1 GiB; existing stock-verifier diagnostic Linux 7.1.8
`b809cfaaf37b-dirty` #63, GCC 13.3.0. Each command records the image hash;
the image is read in place. No compiler, kernel or verifier budget changes.

The earlier closed-dispatch prototype measures uniformly changing selectors
at sizes two, eight and sixty-four. This question covers every size two
through eight and a selector fixed during execution, as with an immutable
operations choice made during initialization. The fixture models that
condition; it does not perform APIC initialization, use actual APIC operations,
derive a target set from Linux or prove a real operations field immutable.

Each noinline target performs one XOR using a distinct repeated-byte constant.
The source switch contains ordinary direct calls to all its known targets.
Every valid selector is tested: thirty-five target-set/selector combinations.
For each, the selector is captured before the 4,096-call loop and stays fixed
across thirty-one sample pairs. Direct entries and switches reference the same
target bodies. Native code runs separately and matches an independent sum
model. All eight targets give distinct sums, and every JIT batch matches that
separate native output. Counts: fifteen loaded programs, thirty-five native
cases, 1,085 timed JIT pairs (2,170 checked timed batches), zero errors.

Timing uses `PERF_COUNT_HW_CPU_CYCLES` for the pinned controller task, including
guest kernel execution and excluding hypervisor accounting. A syscall
tracepoint invokes one entry on `getpid`. Each paired sample measures an
unattached syscall baseline, then direct/switch batches, reversing their order
on alternating samples. Attachment, map setup and three warmup invocations
precede each timed batch. Each result is read after its attachment closes.
The per-call baseline-adjusted counts are `(batch - baseline) / 4096`.
Added dispatch work is the within-sample difference
`(switch - direct) / 4096`; the common baseline cancels. The tables preserve
all samples, negative adjusted values and outliers, and report each selector's
median and middle-half interval. No independent native cycle comparison is
claimed; the native guest supplies behavior only.

Direct entries are nineteen BPF slots / 121 JIT bytes, with 28,684 processed
instructions and 589 states. Switches grow from thirty-two slots / 222 bytes
to seventy-one / 501. Their processed counts grow 32,793→32,845 and states
591→597. Every work limit remains 1,000,000; maximum states per instruction
is four. The count includes the loop, dispatch and reachable target bodies;
it is not the work for a single switch alone. Full verifier logs include named
independent target successes. Sizes refer to each loaded entry's reachable
code, rather than the ELF containing all fifteen entries.

The observed per-selector medians add 5.96–9.97 hardware cycles/call across
these sets. A fixed selector does not remove the compiled branch tree or
dispatch call boundary. The difference also includes selector capture,
register/argument setup and an extra BPF call/return, so it is not an isolated
branch cost. One loaded copy per entry, a single guest timing window, host
scheduling/frequency and fixed set/selector order limit generalization.
No cause involving caches or prediction is established. The prior uniform
experiment has different inputs, selector flow and code; subtracting its
medians from these would not isolate stability's effect. This supports direct
binding when the compiler/runtime proves immutability, not deleting targets
or changing the meaning of a mutable operations table.

Attempt `-01` also admits and executes, but its low-byte XOR constants produce
the same sum over a complete 4,096-input interval for all targets. Such a sum
cannot detect selecting the wrong target. The corrected repeated-byte
constants preserve one XOR per target and make all eight sums distinct.
Both actual attempts remain, and only `-02` supplies the reported timing.

The third requested question is already measured in U's
[original-layout GS arithmetic](../../../../../../experiments/u-imports/percpu-arithmetic-20261011.md).
`review-percpu.py` rechecks its retained four-CPU, 1,024-record native/compiled
tables byte for byte and independently recomputes both counter outputs and
untouched neighboring bytes. It creates no guest or compiler run. The small
CSV records 337 32-bit and 276 64-bit wrapping arithmetic cases, zero value
differences and zero changed-neighbor errors. Readback evidence is
`results/proto-boot-selected-dispatch-20261011-02/percpu-readback.json.gz`;
executions remain under
`results/u-percpu-arithmetic-20261011/vector-footprint-fixed/{native,candidate}/`.

That existing source fixture uses Linux-style GS ADD/SUB/INC/DEC at 32/64
bits. The same original IR is compiled natively and through the product
compiler. Selected typed per-CPU objects and exact write fields supply the
BPF access contract; native uses a private relocated GS area. The sequence
has net `word += low32(amount) + 1` and `full += amount + 1`, preserving
wraparound, zero/sign results and neighboring bytes in all records. It tests
the instruction/storage rule, not native kernel time accounting, arbitrary
concurrent counter updates or a compiled CPU-exclusion runtime. Native GS
execution is in userspace inside a separate native Linux KVM guest. The
candidate image (`145e25bced0a`) contains the published per-CPU operations,
approved typed-store checks and a private diagnostic storage carrier; it is
not an unmodified stock image. The native image is canonical
`b068d04e3e74`, LLVM 18.1.3/pahole 1.31, unchanged verifier limits. Its two
real Linux accounting-function admissions are load-only. Reusing the
existing measurement avoids repeating a question and leaves those scopes
and U's ownership intact.
