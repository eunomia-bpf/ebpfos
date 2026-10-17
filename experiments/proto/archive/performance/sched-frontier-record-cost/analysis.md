# Published record reads: result for U, V, P and RT

Inlining five checked reads from already bounded formal arguments saves
2.8–3.1 ns/call for `splice_balance_callbacks` and 4.1–6.6 ns for
`min_vruntime_cb_rotate` across paired copies. Its eight-byte spill remains.
`sd_degenerate` gains only on paths reaching its changed reads. Keep that
path distinction; whole-input averages hide it.

Raw evidence: `results/proto-sched-frontier-record-cost-20261015-01/`.
Seven KVM guests include one controller-start failure with zero calls.
Six successful guests give 21 complete-object admissions, 288,204 matching
windows and 3,234,630 timed calls. [Counts](counts.csv), [admissions](admissions.csv),
[checks](checks.csv), [guest/image identities](guests.csv).

## Setup and scope

The unchanged baseline is RT's 106-original `context-component` object,
borrowed as derived artifacts, not copied canonical IR/BTF/images.
[Inputs](artifacts.csv). All seven selected functions remain admitted in WK's
latest completed 183356Z table (189 own admissions); the 194939Z follow-up has
not completed admission. This RT object was selected from the earlier 178-root
cohort: 100 of its 106 names remain admitted in that newer WK table. A new
whole-object proof is not a same-context WK admission delta.

The native caller image links a small diagnostic with RT image03's original
machine object. Every existing executable-section prefix and all native BTF
bytes remain unchanged. [Executable prefixes](native-sections.csv),
[BTF](native-btf.csv). Source bodies are not rewritten into native substitutes.
Real `avenrun`, per-CPU runqueues, topology fields and the special balance
callback retain real Linux storage. No private global map is substituted.

Both native and compiled run separately in KVM with four configured CPUs and
only CPU0 online (`maxcpus=1`), CPU0 affinity, one TSC clock and disabled BPF
runtime statistics. The controller checks that single-online-CPU condition.
Outside timing, with preemption/interrupts disabled, it initializes real load
averages/counter storage identically, then restores them afterward. Offline
CPUs remain possible and their allocated topology fields are read by the CPU
sharing queries. This is a controlled body-cost fixture, not BusyBox timing.

Each window uses 32 independent native-layout objects. Run the native oracle,
restore initial bytes, time one call per object, then compare every return
and the entire object array. Native header layouts are checked against BTF.
Sixteen inputs exercise domain flags/spans/groups, callback NULL/local/special
heads, tree children, output offsets/shifts and CPU pairs. The rotation fixture
has both children present; no nullable-child coverage is claimed. There are
63 single-call and 31 32-call windows, three compiled loads per form, three native rounds, and native direct
controls. All bindings and the caller mutex are outside the TSC window.
The final guest alternates three forms over three resident copies for the
three changed functions and seven inputs. [All tails](latency.csv),
[paired tails](paired-latency.csv).

## Compiler change

[shape.cpp](shape.cpp) selects a reader marked `ebpfos.checked.read` with one
ordinary nonvolatile/non-atomic load. Its address must be a constant,
nonnegative offset from a formal argument, and the complete read must fit
an existing published writer extent or typed record size from native BTF.
It clones the complete reader body, then runs ordinary InstCombine/SimplifyCFG.
It adds no pointer fact, field authority, source bound or failure suppression.
The ordinary verifier checks the resulting loads; its rules/limits do not change.
[Exact selected sites](sites.csv), [nine host controls](controls.csv).

This selects the runqueue callback field at 2584 within extent 2944, domain
flags/groups at 60/16 within 168 bytes, and two child-pointer fields at 8/16
within the existing 240-byte enclosing extent. The domain's flexible-array
span at 168 and reads through loaded child pointers stay out of line. No
unknown scalar address is promoted into a trusted pointer. The original
allowance and contracts of every other function remain.

The cleanup control changes no source-root instructions after function-address
resolution. The inlined form changes exactly the three measured roots; 103
others remain equal. [Bytecode comparison](bytecode.csv). Do not credit
cleanup timing differences as compiler wins. [Final-source replay](replay.csv)
reproduces both executed transformed ELFs byte for byte.

## Results and attribution

Median across 16 input medians in 32-call windows (ns/call):

| body | native | original compiled | reads inlined |
|---|---:|---:|---:|
|sd_degenerate|3.75|9.22|9.53|
|splice_balance_callbacks|3.75|7.81|4.69|
|min_vruntime_cb_rotate|8.44|31.56|26.88|
|get_avenrun|3.75|7.50|7.50|
|cpus_share_cache|3.91|9.38|10.63|
|cpus_share_resources|3.91|10.00|11.88|
|nr_context_switches_cpu|3.13|6.25|8.44|

The last four bodies are unchanged controls; their different absolute times
are placement/measurement variation. Use the paired comparison for causal
changes. [All input medians/p99](comparison.csv), [summary](summary.csv).
Paired rotation savings are 5.31–5.63 ns by input, 4.06–6.56 across copies.
Splice saves 2.81–3.13 ns, positive in every copy. Domain paths that reach the
changed reads save 2.5–2.8 ns; paths returning before them vary−0.31..+0.31 ns.
[Paired differences](paired-summary.csv).

JIT splice 87→61 bytes and one reader call→zero; rotation 371→346 and eight
static calls→six. Its one 8-byte spill persists. Domain 185→243 bytes and four
static calls→two; guards move into the caller. Static guard counts are not
dynamic costs. [Code](code.csv), [frames](frames.csv), [IR census](ir.csv).
Non-sleepable entry-context proof work is 4907/4907/4860 instructions for
original/cleanup/inlined, with 55 declared source-write records and the matching
ordinary libbpf SDK. The 55 is the prepared declaration count, not an
independent kernel readback of every record. These are load-only context
checks; no entry is activated.

Across 106 roots, four have loops, 27 have named inserted NULL checks, seven
spill and three call native boundaries. None of those native-call roots is
timed here. [Census/ranking](contributors.csv). Among these seven measured
bodies, repeated checked calls explain the largest demonstrated removable
cost. Code generation and remaining checks account for an unresolved combined
remainder. Spill removal is not this transformation's gain. Loops/native calls
cannot be ranked from these untimed examples. Previous
[four-step loop composition](../sched-priority-callback-groups/README.md)
remains the largest historical demonstrated win, about 260 ns on long CPUpri
scans; CPUpri is absent from this 106-root object. Do not merge unlike objects
into a workload-weighted total.

Coverage grows to 107 distinct historically timed scheduler functions. Within
this 106-root set, 71 had older timings and seven more are measured now; 28
have never been timed, and 99 are not retimed in this object. [Coverage](coverage.csv).
RT still owns live switching, its journal and quiescence. This experiment
adds zero live-entry credit and does not resolve its preparation refusal.

For U/V: inline bounded-formal readers after publication contracts preserve
bounds; retain the complete reader and let normal checking reject unsupported
loads. Preserve child-pointer types before attempting their remaining reads.
For P: no new checker facility is required for these five loads. For RT: the
same complete object and both compiler forms pass the normal non-sleepable
entry load context; use existing publication checks, not the private timing
caller, for the real set switch.

[Diagnostics](diagnostics.csv) retain an initial LLVM18 attribute-API compile
error and the failed dynamically linked controller guest. The static rebuild
supplied the successful paired run; no failed guest receives timing credit.

The completed raw run was deleted after publication under the shared-disk
cleanup instruction. [Removal record](cleanup.md), [pushed citations](retirement.csv).
