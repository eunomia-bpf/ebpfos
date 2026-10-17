# Direct binding costs and the randomize_page timing discrepancy

Question: where does RT's instrumented 37.5 us `randomize_page` interval come
from, and can a bound call enter normally verified BPF without per-call
switching bookkeeping?

The [typed direct-call follow-up](../../native-abi/link-call-directions/README.md) completes
both scalar call directions, including entry without an argument-frame adapter.

The [outer-entry follow-up](../outer-entry-cost/README.md) now measures the
complete original entry with a common graph observer: removing RT measurement
code saves about0.39–0.45us, while the remaining observed whole-entry gap to
separate native Linux is0.26–0.31us. Those scopes include tracing and are not
an additive decomposition of the earlier inner timer.

## Setup

Read the preceding [body-cost study](../admitted-call-cost/README.md) and
[native static-call control](../native-static-call-cost/README.md) first. The
latter measured native calls only. This prototype adds actual stock JIT
targets and a publisher-only task drain, and controls the clocks behind RT's
reported real-entry interval. All programs receive normal verification; no
verifier/JIT/budget change, code cache, new operation or whole-image batch.

Attribution uses RT's exact Linux 7.1.8 #6 image, SHA-256
`ce79bfa9328c654e6c419cf3bc79c91659e4e7bfae683a8b8f137cfa3f31f134`,
Clang/LLD 18.1.3. The original `component19.o` replaces the actual
`randomize_page` entry; its source body and native `get_random_u64` dependency
are unchanged. Eighty BusyBox execs supply at least 64 retained source
intervals per condition. Controlled runs use one vCPU to avoid the observed
cross-CPU TSC skew and select the ordinary `tsc` and `hpet` clocks in turn,
with the existing RNG return observer absent/present. Clocks are recorded
before and after each phase. Native Linux runs separately on the same image,
with the same clock selection and BusyBox workload. Each condition retains
64 complete intervals: 512 in total, with 256 exact RNG-to-result matches
when the RNG observer is enabled. Independent guests' random words differ.

Six diagnostic syscall entries measure empty calls, source arithmetic with a
supplied RNG word, the native RNG, the complete source body, RT instrumentation,
and a clock read. Three loaded copies, 127 single windows and 31 windows of
32 calls, retain all samples. The full diagnostic entry specializes the
shared read helper per static use because the new caller's pointer types
otherwise reach the observed shared-instruction refusal. The source and
checks remain; 375 slots/2,090 JIT bytes differ from the real-entry object.
Its diagnostic sample capacity resets before timing, so every invocation
retains its internal clocks. A compiler barrier and explicit noinline call
boundaries retain the arithmetic/body calls inside the timing loop. Earlier
hoisted controls remain raw but supply no per-call body price.

The binding test uses the existing four-vCPU, 1-GiB Linux #63 image
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
GCC 13.3.0 for the carrier and Clang 18.1.3/BPF v3 for the JIT targets.
It uses `kvm-clock` and separate native/compiled boots. Three independently
loaded BPF copies return the same two-scalar expression as the native
control. Compiler barriers keep the native calls inside the loop. 201
single-call windows and 101 windows of 4,096 calls rotate the call order;
timers, test transport and publisher locking are outside each ordinary call.
Single-call brackets include the timer floor. No samples are discarded.

## Result

The historical native guest kept TSC. The historical compiled guest marked
TSC unstable because of inter-CPU skew and switched to HPET. Their 0.340 us
and 37.495/37.640 us intervals therefore do not isolate compiler or activation
overhead. Moreover, that clock starts **inside** the entry, after activation
and the test hold, and cannot measure their cost.

On the exact image, the final source intervals are:

| Clock / RNG observer | Original native median | Compiled median |
| --- | ---: | ---: |
| TSC / absent | 180 ns | 70 ns |
| TSC / present | 230 ns | 115 ns |
| HPET / absent | 20.820 us | 20.605 us |
| HPET / present | 38.240 us | 38.155 us |

These are instrumented intervals, not timer-free body costs. Native fentry/
fexit sampling spans observer exit/entry machinery; compiled sampling starts
and ends inside its replacement. The smaller compiled interval therefore
does not establish a real-entry speedup. The paired empty and clock controls
show roughly 18–20 us per HPET clock read. The observer's clock lies inside
the source interval; the source interval's own ending clock adds another.
This explains the scale of the old 37.5 us figure. A literal additive
decomposition from independently timed medians would overstate precision.
TSC hot controls measure 25–34 ns for the native RNG call, 30–39 ns for the
source body including RNG, 11 ns for arithmetic with a supplied word, and
112–122 ns for the complete instrumented entry. The additional-clock control
is about25 ns/call, against2.5–3.1 ns for its empty call. These contrasts
include different call/loop layouts and are not an additive cost breakdown.

The direct-binding control includes the two scalar arguments' stack setup:
**4.86–4.90 ns/call**, versus **2.13–2.15 ns** for a direct native scalar
call in the same guest. The excess is about **2.7 ns**, not zero. With an
already constructed frame, direct bound JIT calls are **2.74–2.76 ns**.
Adding ordinary tracing enter/exit guards gives about **13.75 ns**; this
does not isolate RT's complete original activation trampoline.

Four deliberately held calls retain their old generation while the publisher
has patched the call site but has not finished its task grace period.
Sixteen switches with four concurrent task workers have zero mixed results
or late retired-generation counter increments in the recorded 2-ms windows.
The final recorded counters exceed 2.5 billion calls; these are bounded
observations, not proof of every interleaving. All six targets admit with
unchanged limits. Module unloading succeeds after deferred references drain.

## Exact shape for RT

`activation.c` uses Linux `static_call_update` once at publication to bind
the admitted program's existing `bpf_func`. The steady path is argument
setup, a patched direct call, the ordinary stock JIT body, and return.
It performs no binding lookup, lock, atomic operation, version-counter
update, reference acquisition or read-side RCU operation per invocation.
The two-scalar adapter constructs exactly two argument words on its stack.
Publication checks that the program's proven context accesses fit those
words, as well as its program kind, JIT presence and non-sleeping context.
These checks happen before publication, not on each call.

The publisher acquires the next program reference, patches the entry, waits
with `synchronize_rcu_tasks()`, then releases the old program reference.
Every tested invocation runs in task context and cannot sleep, so an old
task's voluntary quiescent state follows its complete invocation. Existing
version-local callees must remain bound to their own immutable code graph;
patching a shared helper midway through an old call would violate this rule.
The hold flags and worker counters are test instrumentation, absent from the
timed ordinary path.

This establishes the small non-sleeping task fixture. Sleeping calls,
interrupt/NMI entry, data migration, all callers/aliases, arbitrary kernel
pointer contracts and general graph retirement need their own treatment.
It is not a direct replacement of the original scalar Linux ABI by a
different unchecked BPF context, and gives no new WK execution credit.
The native carrier is a prototype, not a product runtime implementation.

[Short analysis](analysis.md), [historical clocks](historical-clocks.csv),
[historical interval splits](historical-intervals.csv), [real entry](real-entry.csv),
[clock records](clocks.csv), [RNG result matches](source-matches.csv),
[activation timings](activation.csv), [paired differences](activation-differences.csv),
[controls](attribution.csv), [switch checks](checks.csv), [switch times](switches.csv),
[admission](activation-admission.csv), [attribution admission](attribution-admission.csv)
and [attempts](attempts.csv).

Raw: `results/proto-bound-entry-cost-20261015-01/`. Canonical IR/BTF/images
are not copied. RT retired its image during this work; the runner reads the
retained exact compressed image into an anonymous memory descriptor, without
creating a disk image. Failed preparations and guests remain compressed.

```sh
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage build
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage attribute
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage oracle
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage activation-build
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage native
python3 experiments/proto/archive/performance/bound-entry-cost/run.py --out results/NEW --stage compiled
python3 experiments/proto/archive/performance/bound-entry-cost/report.py --raw results/NEW
```
