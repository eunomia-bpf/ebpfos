# RT handoff: one linked graph, one caller boundary

The full135-member object was tested and **does not admit yet**. Do not publish
it or replace failed members with native bodies. The frozen complete source
selection is in `whole-cohort.csv`; raw final full-object attempt is11-load.
Ordinary verification and its limits remain unchanged.

First resolve instruction bindings against the actual execution image. The
retained WK bodies contain image-local IDs. `link.cpp` moves79 uses of five
already registered operations to RT image
`4da1eb99f71584a51832174fd788cd3179e04f9f720bcdfeef86e9c233add061`.
Keep the operation, source arguments, clobbers, exception and memory facts;
relocate both its call ID and any embedded descriptor ID together. Preserve
recipe/offset bits. `relocations.csv` gives exact old/new IDs. Unsupported
payload encodings refuse. Prefer binding before final proof-call emission;
this prototype checks/re-emits only the compiler's existing proof-call format,
not Linux assembly. No new instruction implementation or JIT is involved.

That exposes the actual complete-caller stop:

```text
1334: call __wk_btf_7570646174655f72715f6176675f69646c65
R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_
Caller passes invalid args into func#148 ('update_rq_avg_idle')
processed 297 insns (limit 1000000)
```

The earlier caller layout reaches the same class at `calc_global_load_tick`
after601. A diagnostic map allocation is not the actual typed kernel object.
RT/V need the real caller/object producer, with the existing argument, lifetime,
write and context contracts intact. Neither a cast nor deletion of a check
supplies it. These are caller refusals before whole-program admission, not
new rejections of those functions' own bodies.

The executable switch prototype uses the63 previously admitted scalar-body
adapters, linked into one normal object per version. It keeps all63 source
bindings active together; a separate marker is fixture code, not a64th Linux
function. It proves the following publication sequence for four known,
non-sleeping test callers:

1. Load/check the whole new linked object normally. Resolve every export to
   its independently checked global subprogram and matching physical ABI.
   Pin the parent graph once. Prevalidate the entire target array before any
   patch; a bad final root index refuses without changing the group epoch.
2. Request one boundary outside function calls. Every registered caller
   finishes its complete enclosing batch, reports completion, then waits.
   Wait for all callers. A held old enclosing call prevents publication even
   when the other three have parked. No function-entry accounting is added.
3. While all callers remain parked, update every Linux static-call site to
   its already resolved address. No caller can see the partially patched
   prefix. Validate the cold target array and adopt the new parent reference.
   The tested patch is64 bindings:63 bodies plus the enclosing marker.
4. Drop the old parent reference only after the old callers drained and all
   sites changed; resume callers only after the complete set is installed.
   Internal version-specific edges must remain bound to that version's graph.
   This scalar set has no source callee edges, so it does not test the larger
   scheduler's cross-function graph or state migration.

`carrier.c` executes that sequence. Linux owns text patching and normal BPF
program destruction. Calling `static_call_update` from a `stop_machine`
callback is not this sequence: that API can take sleeping locks. The fixture
parks callers while the publisher remains in normal process context.
A real scheduler implementation needs the equivalent complete boundary for
all actual callers and contexts; these four test threads do not provide it
for Linux scheduler, interrupt or NMI entries. Arbitrarily stopping a CPU
also does not prove an old enclosing call has returned. This obligation
remains with RT's real-entry integration.

The ordinary path is just the patched direct call, admitted body and return.
There is no binding-table read, lookup, lock, atomic, reference count or
reader registration per source-function call. The test batch boundary pays
its own outer check/scheduling point. Caller-object and native ABI contracts
for the other72 bodies remain essential; `u64(4×u64)` is only this fixture ABI.

Two normal objects admit:65 BTF function records,64 explicit independent
global validations,590 slots /4558 JIT bytes /2134 processed instructions
per object. Both final KVM guests use actual `tsc` before/after, ordered TSC
reads on CPU0,2200000kHz, identical inputs, return hardening and native oracle.
All477792 timed windows and130550616 worker source calls match. Both
held-call tests prevent early publication, then all four callers resume;
zero generation/result/patch-target mismatches. Complete patches take
10.57–11.21ms; boundary times1.07–1.34ms include the deliberate hold schedule.
No135-entry switching cost is extrapolated from this subset.

Timing medians/tails, exact call instructions, all failures and the two
image/cohort scopes are in [the analysis](analysis.md) and adjacent CSVs.
The135-member all-active target is open; the full program has zero publication
and no real-entry replacement credit. The63-body success is a direct-binding
mechanism test, not a substitute scheduler or a whole-kernel workload result.
