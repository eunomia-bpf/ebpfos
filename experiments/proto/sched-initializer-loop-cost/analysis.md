# Scope and method

Raw: `results/proto-sched-initializer-loop-cost-20261015-01/`. The primary121
cohort has `attempts/02-native`, `03-compiled` (controller exit2), `04-combined`
and `05-context`. Its first compiled guest completes fifteen admissions and
all three forms' measurements before the fourth form correctly refuses.
Those completed results are retained; the refused form has no execution
credit. The current137 child has `attempts/02-native`, `03-compiled` (emitted
metadata diagnostic), `04-compiled` (exact RT baseline) and `05-context`.
Each attempt contains its same-named compressed guest directory, logs,
clocks, program verdicts, JIT bytes and samples. Host preparation, compiler
replays, negative controls and frame audits are adjacent. No whole-image
compiler batch was run.

Four configured vCPUs/2 GiB, CPU0 affinity, onlyCPU0 online, TSC selected before
and after. Both sides of each cohort use one derived diagnostic native image.
Source bodies and complete BTF match their respective borrowed native image:
[native audit](native-audit.csv). Original Linux is also run in a separate
guest. Inside each request, an untimed native sequence produces the expected
bytes/returns, then the source body is timed. Lookup, mutex, argument seeding,
copy/compare and restoration occur outside the timestamps. Ordinary static
calls are patched before batches; no per-call activation lookup/lock/atomic.
Native operations inside the bodies remain timed. Preemption and interrupts
are disabled during controlled batches; this does not prove all-task drain or
NMI-atomic publication.

The initializers receive32 independent native C `rt_rq`/`dl_rq` records with
actual BTF size/member assertions. The initial bytes are0xa5, as permitted for
fresh uninitialized storage; source reads only initialized scalar bitmap
bits, and writes list links/fields before their use. Neither initializer
reads those initial pointer bytes. The complete record arrays are compared,
including pointers and preserved padding. Their sixteen labels repeat this
same initialization case with the actual default bandwidth globals; other
bandwidth settings are unmeasured.

`cpu_in_idle` takes an instruction address, not a CPU number. Both classifiers
use actual cpuidle/scheduler/lock text boundaries, adjacent values, zero and
ULONG_MAX. Their scalar results match at every tested boundary. Hook removal
uses CPU1's actual `cpufreq_update_util_data` slot while CPU1 is offline. Its
initial pointer alternatesNULL/a valid native C callback record; source always
storesNULL. A32-call sequence therefore has one initially non-NULL store and31
already-NULL stores in odd cases. Snapshot/restore uses real per-CPU storage;
no BPF map substitutes for it. The callback is never invoked.

# Compiler forms and admission

`shape.cpp` uses LLVM ScalarEvolution to require the actual trip count100.
Ordinary loop unrolling makes groups of four or expands all100 iterations;
InstCombine/SimplifyCFG fold resulting index calculations. Volatile stores,
instruction operations and compiler barriers remain in their original order.
There is no loop truncation, memory-store coalescing or external continuation.
Host controls refuse count99 and an unknown count before emitting a changed
object. [Controls](controls.csv).

|121 form|Prepared rows|Functions incl. driver|Processed|JIT B|
|---|---:|---:|---:|---:|
|original|356|141|17,615|21,390|
|four iterations|356|141|17,215|21,520|
|all100|356|141|16,813|25,442|
|four + deadline inline, first attempt|356|refused|12,155|—|
|four + deadline inline, corrected declarations|359|141|17,256|21,814|

The real refusal is `field authority missing for func#92 type60095 off96
size8`. Inlining moves the bandwidth callee's source stores into the caller;
the original caller table does not describe them. The existing C++ source
field extractor finds the final writes. `declarations.cpp` retains every
prepared row and adds only final stores of the inlined parent: offsets80/88/96,
size8, exactly the retained callee's three source fields. Other owners and the
callee retain their original declarations. Final-only rediscovery would lose
two earlier rows, so it does not replace the source table. The kernel checks
all359 rows before loading; no field/value/lifetime check is weakened.
[Added declarations](added-declarations.csv), [all verdicts](admissions.csv).

Each successful121 form has five resident syscall copies plus one ordinary
non-sleepable replacement-context admission. The current137 original/full
forms have three copies in each of two compiled guests plus one replacement
admission each. All137 originals and18 support globals remain (156 with load
driver),372 rows in both forms,18,001/17,199 processed. No entry is published
by a replacement-context check. [Current verdicts](current137-admissions.csv).

The current exact baseline is RT's published `049b3d9…` ELF byte-for-byte. A
no-op LLVM re-emission changed17 BTF bytes by reordering five forward/type-tag
records for three types. All137 code bodies and global references matched;
the complete BTF graph matches under the recorded five-ID renaming. The
initial emitted-object guest stays separate. We then remeasure using RT's
original ELF rather than changing its BTF. Full unrolling changes only
`init_rt_rq`; the other136 bodies and global references match.
[Bytecode](current137-bytecode.csv), [BTF graph audit](current137-btf-audit.csv),
[renaming](current137-btf-renaming.csv), [identities](cohort-identities.csv).

# Costs and attribution

Current137 initializer medians: native232.19, original268.60, full242.04 ns.
Per-copy/input native-control-adjusted gains are16.56–30.00 ns; median26.88.
The source bit operations appear as actual `btr`/`bts` instructions, with zero
native calls or frame operands. Full code contains100 static `btr` sites and
one`bts`,202→4,250 B, no spill slots in either form. Loop/index arithmetic and
branches change together; this does not isolate a per-branch or per-uop cost.
Input0's32-call-mean p99 is native234.07, original270.63, full244.38 ns; its
individual-call p99 is300/380/360 ns. [Per-copy tails](current137-latency.csv),
[contrasts](current137-contrasts.csv), [executed code](current137-code.csv).

Earlier121 four-iteration code grows202→332 B and saves about15.6 ns; full code
grows to4,254 B and saves about26.6 ns. All same-cohort contrasts stay separate
from137 timings. Deadline inlining removes one BPF call, grows its parent
78→372 B and moves three callee address guards into it. It has no spills and
gives control-adjusted changes−0.63…+1.25 ns: no reliable gain. Unchanged
classifier/control bodies also move by small amounts across resident copies.

Current137 root inventory: eleven spilling functions/192 B,62 roots with93
named NULL sites, eight roots/ten loops, nine roots/seventeen native source
call sites. Unrolling removes one root loop without changing spill/NULL/native
call counts. Standard per-CPU helper calls are distinct from native source
calls; hook removal retains one and its gap is about2.5 ns. Text classifiers
have no memory reads, calls, inserted NULL checks or spills; their1–2 ns gaps
are code generation. These five have no saved external loop state. Counts
alone assign no dynamic price. [Inventory](current137-inventory.csv).

The larger demonstrated removable arithmetic cost remains the previous
linked accounting study's~150 ns on zero-high products. This run supplies a
new26.6 ns loop/code-generation improvement, not a remeasurement of that
accounting result. Spills, checks, native calls and iterator state retain their
separate earlier evidence; no additive or workload-weighted whole-set ranking
is claimed. Controlled historical coverage is107/137 names;30 remain untimed
(including three always-trapping functions), and132 are not retimed here.
All five new bodies remain own-admitted in WK215253Z; none was observed in
RT's workload. RT separately owns135 active together and its rollback journal.

All601,600 recorded windows/6,752,000 timed calls match. Warmups/oracle/preflight
requests add928,000 unrecorded timed calls; every request also performs an
untimed native sequence. These do not become extra recorded samples. The
initial host negative-control binary had a duplicate-main compile failure,
fixed before tests; its first host log was overwritten by the rebuild. An
early report invocation raced the context receipt, then read the completed
receipt. Neither is a verifier/runtime failure or receives execution credit.

Finished raw output was removed after the measurement commit was pushed;
[retirement record](cleanup.md) retains the path, byte count and reader check.
