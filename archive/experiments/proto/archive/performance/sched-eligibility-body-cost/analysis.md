# Result and limits

Raw evidence: `results/proto-sched-eligibility-body-cost-20261015-01/`.
`attempts/02-native` through `10-fast_reassoc` contain eight separate timing
boots; `11-paired` alternates four resident forms and native controls.
`rt-context-01` checks RT's current entry object without executing it.
All ten boots use KVM, four CPUs/2 GiB and actual TSC readbacks before/after.
The nine timing boots use diagnostic image `1dbefd28b3f8417c`.
Both guests report Linux 7.1.8; the native compiler, LLVM passes and BPF backend
are Clang/LLVM 18.1.3. Full version strings are in [toolchain.csv](toolchain.csv).

## Same inputs and timing

The unchanged RT ELF is `c88914d1ef381b31…`, with 135 originals, 153 global/
support functions and 842 source-write declarations. The two selected bodies
also admit in WK's completed `150941Z` 208-member table; that newer table is
selection feedback, not a claim to have timed its emitted objects.

The built-in diagnostic initializes 32 independent native `cfs_rq` and
`sched_entity` objects per batch. Native BTF generates assertions for every
named non-bitfield offset and both complete sizes. These are private native
C test objects, never substituted for kernel globals or installed into the
scheduler. Twenty-four states cover no/current/not-on-rq branches, shifted
weights, negative keys/averages, signed 32-bit endpoints, 2^32 products and signed 64-bit
extremes. They are test states, not a measured workload distribution.

For each state, the actual original native function produces the oracle
outside the timer; objects reset before the entire window. After timing,
every complete object byte and every result is checked. Eight logical state
words normalize pointers for comparison across guests. All 252,672 windows
and 2,835,840 timed calls match; the native oracle also runs separately.

Calls are direct `static_call` bindings to the actual native entry or JIT
global body. Binding, parent references, lookup, the fixture mutex, preemption/
IRQ control and oracle/reset work stay outside each TSC window. Source
functions pay none of those per-call activation operations. The timer brackets
63 single-call or 31 32-call windows per copy/path/state; both directions
alternate. No clock-floor subtraction is made. Single-call medians cluster
at 30–40 ns with about 10 ns timer granularity, so they cannot resolve the
few-nanosecond transformations. Single-call tails and window-mean tails
remain distinct in [latency.csv](latency.csv).
With only 31 batched windows per copy, the empirical p99 is that copy's
observed maximum, not a population tail bound.

## Arithmetic and attribution

The 109-byte native eligibility function becomes 707 JIT bytes. It contains
one compiler NULL trap, nine protected-read address-range guards, eight
multiply instructions, four saved registers and two 8-byte spill slots.
Four range guards execute without a current entity; nine execute when the
current entity contributes. There is no loop, saved loop state or native
call to charge here. The unchanged `avg_vruntime` control has four range
guards, no spill and 424 JIT bytes.

The compiler has expanded a signed 128-bit product into 32-bit partial products.
The C++ recognizer checks the complete low/high expression and signed
comparison before either change. Carry reassociation calculates intermediate
carries earlier, shortening live ranges. It leaves eight multiplies and all
guards, removes both spills and one saved register, and cuts JIT size to 650 B.
The signed 32-bit guard additionally uses one full 64-bit multiply on the selected
path; the complete wide calculation stays on the other edge.

The paired run alternates baseline, short multiply, carry and their combination
across three copies on CPU 0. For key 127/load 1, baseline 14.06 ns becomes 12.19 ns
with carry and 10.00 ns combined; paired savings are 4.06 ns in all three copies.
For the wide no-current case, carry saves 1.56–1.88 ns; the combination saves
0–0.31 ns. For the large-load current case, carry saves 0.63–0.94 ns and the
combination ranges from a 0.31 ns loss to a 0.31 ns gain. The short multiply alone
loses 0.63–1.25 ns on both wide cases. This is a workload-dependent tradeoff,
not a universal choice of the combined form.

Native controls have zero median paired changes. The unchanged compiled
control ranges from −0.63 to +0.63 ns across copies/cases, despite identical
JIT bytes. Cleanup alone has identical executable bytecode and JIT, yet a
separate guest shifts by about 0.63 ns. Small differences require these controls.
Do not add the individual transformations' savings or assign all carry gains
to the two spill slots. The smallest differences are comparable to the
unchanged control's spread. Outlining alone/with the short path is slower in the
separate runs and still spills 16 B inside its helper.

Across the retained set, arithmetic expansion and lost pointer facts remain
the largest demonstrated compiler opportunities. Previous cputime/PELT,
checked-task-input and scalar-view results use their own protocols and
images, so they cannot form one weighted whole-set ranking. The carry change
reduces the retained spill census from two functions/72 B to one/56 B; native
calls, all 48 compiler NULL checks and four loop-bearing bodies remain unchanged.
Sixty-one retained originals and the enlarged WK cohort still need timing.

## Admission and exact scope

There are 33 timing-object admissions plus three checks of RT's **current**
entry object in `TRACING/BPF_TRACE_REPLACE`, non-sleepable. All 135 originals
independently check on every load; outlined forms also check their scalar
helper. Every load carries all 842 write rows. The largest processed count
is 15,521 under the unchanged 1,000,000 limit. RT-context baseline/carry/combined
counts are 15,517/15,478/15,496. No checks are removed or budgets changed.

Only `vruntime_eligible` changes computation. 133 originals keep exact raw
bytecode; `cpupri_find` only changes the ELF relocation addend of its stored
function address. The report resolves it to the same target before comparing;
it does not rewrite executable bytecode. Baseline and cleanup retain all 135
exact raw extents. Native executable prefixes in 19,752 sections and all
2,599,655 existing BTF bytes remain identical; selected native instructions
only permit normal final-link relocation differences. [Code audits](bytecode.csv),
[RT-object audit](rt-context-bytecode.csv).

Initial host diagnostics include an outline live-out check run before cloned
uses were remapped, mixed admission CSV columns, and an overly strict raw
extent comparison that correctly caught the function-address relocation.
Their corrections do not change measured executions. The borrowed U libbpf
archive retires before a paired-controller rebuild; that build failure stays
in `attempts/07-variants`. Rebuilding against RT's retained archive restores
the ordinary loader. Earlier controllers were already statically linked.
No typed-global lowering is missing. Compressed source/command snapshots,
ELFs, verifier logs and full timing records remain in the raw root.

This adds no installed Linux entry and does not establish RT's whole-call
quiescence. The prior [RT readback](../sched-linked-state-cost/handoff.md)
records 87 installed entries and at least six with retained execution samples;
the direct publication visibility point still must not be described as a
drain of old calls. RT owns completing that milestone.


Retained artifacts: `results/proto-sched-eligibility-body-cost-20261015-01/work-retained.tar.gz` preserves 168 regular files and 10 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.
