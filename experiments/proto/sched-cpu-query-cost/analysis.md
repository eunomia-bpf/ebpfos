# Measurement

Raw `results/proto-sched-cpu-query-cost-20261015-01/` contains separate
`attempts/05-native`, `06-compiled`, `07-packet`, `08-clean`, alternating
`09-paired`, and `rt-context-01` KVM records. Four CPUs/2 GiB, CPU0 caller,
TSC before/after, BPF statistics disabled. All five timing guests use the
same diagnostic image; the entry-context admission uses P's RT handoff image.

Native BTF checks native object sizes and every named non-bitfield offset.
Inputs include all sixteen CPU pairs from CPUs0–3; policy CPU masks and both
DVFS flags; nonempty/empty group masks; valid/invalid scheduling policies;
valid empty RT queues and single-task priority queues; and stop-task execution
clock writes. CPU capacities and per-CPU callback storage stay real Linux
objects. `single_task_running` reads the real CPU0 runqueue under its native
lock, held outside timing: only `nr_running=1` is observed. These cases do not
establish heterogeneous-capacity or arbitrary runqueue coverage.
[Domains](domains.csv), [exact logical inputs/results](inputs.csv).

Each input/copy/path has63 single-call and31 thirty-two-call windows. The
fixture initializes once per window. Repeated setter calls are idempotent;
readers reuse the same object. The native reference call, construction,
record packaging, binding, references, locks, IRQ/preemption setup and state
comparisons are outside the entire TSC interval. Every individual returned
word matches the native reference; complete fixture bytes match after each
window. Pointer returns become object-relative offsets between guests.
All336,144 windows /3,772,680 timed calls pass, including separate native
execution. This prices body/direct-call loops, not record construction or
BusyBox's input frequencies. [Checks](checks.csv), [timings](comparison.csv).

The full RT baseline object is `c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`.
All135 original GLOBAL functions and842 writer rows remain in every load.
Eighteen timing-object loads and two actual non-sleepable native-entry-context
loads pass. The latter checks baseline/transformed at15,517/15,455 processed
instructions, 3533/3451 slots and153/152 functions including helpers; one
unused weak reader disappears. The unchanged work limit is1,000,000.
No verifier, kernel or JIT changes. [Admissions](admissions.csv),
[entry context](rt-context-admissions.csv), [toolchain](toolchain.csv).

# Compiler change and attribution

[shape.cpp](shape.cpp) recognizes an existing exactly-one-word saved-argument
description, its final pointer formal, and a direct checked-reader call at
byte offset0. The reader must load and return one nonvolatile, nonatomic i64
from its first formal; unexpected memory writes reject. The existing terminal
failure instruction is retained. LLVM inlines the actual reader and ordinary
InstCombine/SimplifyCFG cleans the caller. No new trusted/nonnull assertion,
bound, load replacement, runtime cap or source-value constant is introduced.
Loaded-address object reads remain separate checked helpers.

The generic rule matches10 originals, with no name predicate. Three execute
here; the other seven receive admission, not new execution evidence. Host
controls reject a missing record description, an offset8 read beyond the
word and a volatile reader, then restore all10 matches. The cleanup control
runs the same late passes without inlining. All125 other computations remain
identical after resolving stored function addresses;124 are raw identical.
The base reproduces all135 original computations exactly. Final C++ replay
reproduces all three emitted ELFs byte-for-byte.
[Controls](controls.csv), [bytecode](bytecode.csv).

Trial-paired median savings, ns/call, ranges over seven inputs and medians
across three resident copies:

| Body | Cleanup vs baseline | Inlined read vs baseline | Inlined read beyond cleanup |
|---|---:|---:|---:|
| `cpufreq_this_cpu_can_update` | −0.63–0.00 | 1.88–2.50 | 1.88–2.50 |
| `group_balance_cpu` | −0.31–0.00 | 1.56–2.19 | 1.56–2.81 |
| `pick_task_rt` | 0.31–0.94 | 2.19–2.50 | 1.56–1.88 |
| unchanged `cpus_equal_capacity` | 0.00–0.31 | 0.00–0.31 | 0.00 |

Native trial-paired controls have zero median differences. Savings are paired
differences, not subtraction of independently summarized medians. There are
31 bulk windows per case: p99 is their maximum, not a stable workload tail.
For example a cleanup cpufreq case has a231 ns/call p99 while its median is
about20 ns. All raw tails and negative samples remain.
[Paired distributions](paired-latency.csv), [paired differences](paired-summary.csv).

All eight functions have zero compiler spill slots and no source loops or
native Linux boundary calls. JIT callee-save pushes still cost instructions;
they are distinct from compiler spill slots. The three changed bodies lose
one checked BPF call each, retain the copied range guard and grow their JIT
code:275→304,204→223 and277→273 bytes respectively (cleanup pick277→257).
Caller inline range guards rise1→2,0→1 and0→1, because the reader moved there.
The remaining helpers retain their guards. This measures removing a call,
not removing a memory check. Pick's three outlined scalar operations and
other object readers remain; cpufreq retains a volatile reader implemented
as eight separately checked byte loads. CPU/per-CPU helper intrinsics are
not source calls through the native boundary. [Code](code.csv),
[frames](frames.csv), [helper checks](read-helpers.csv).

# Scope and recovery

WK's completed `172810Z` table has178 own-admitted bodies of827, compiler
ec8368481/image0f682802abb4. All eight selected names are admitted there;
this fixed RT object predates that compilation. Historical timing coverage
is97/135;38 remain untimed, including two loop bodies, one spill-bearing
body and three native-call bodies. The [handoff](handoff.md) ranks the available
controlled changes without claiming a full dynamic or workload-weighted ranking.

RT's separate committed `ed4bf6405` run now activates110 together and observes
12 compiled functions per version. Five of these eight are in that active
set; the three saved-argument interfaces still need native register lowering.
The fixture binds eight typed test sites, adds zero real entries and proves
no whole-call drain. RT's journal/rollback result is separate evidence.

RT's borrowed build vanished during setup. Compressed archive members recover
only its derived components/libbpf; its original native image is read into an
anonymous memory descriptor, never copied to disk. A frozen prior linker and
retained pahole1.31 restore the diagnostic build. Failed attempts retain the
missing path, a C++ declaration error, a changed live-linker assumption and
incorrect descriptor-path resolution; a premature report extraction also
stops honestly before its coverage table exists. Subsequent builds/extracts
pass. All19,752 original executable section prefixes and2,599,655 BTF bytes
remain identical. [Native audit](native-sections.csv), [BTF](btf.csv).

Replay `run.py --out <raw> --stage build`, `image.py --out <raw>`, then stages
`variants`, `native`, `compiled`, `clean`, `packet`, `paired`; run `context.py`,
`report.py`, `audit.py`, `details.py` with the same `--out`, reports first.
C++ implements transformations; Python only orchestrates and extracts.


Retained artifacts: `results/proto-sched-cpu-query-cost-20261015-01/work-retained.tar.gz` preserves 188 regular files and 20 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.
