# Direct BPF binding publication after complete entry drain

Step 3 passes in the supplied two-entry execution domain: 528 source requests,
1,056 Linux initializer calls and 1,048,576 benchmark initializer calls match
separate native KVM. Sixteen held calls return wholly in their starting
version. Sixteen attempts to patch while held refuse; sixteen late entries
refuse while closed. Eight stale inverses cannot remove the current binding.
There are sixteen successful forward/reverse publications and no observed
mixed version, state difference or lost call. [Results](switch-results.csv),
[attempts](switch-attempts.csv).

New product C `runtime/link/compiled/extension.c` combines the existing execution
inventory, closed admission and complete zero-drain check with the real direct
BPF binding. It holds the inventory writer across kernel patching and entry
publication. A failed patch preserves the selected graph and closed admission.
The inverse takes another closed drain and checks its version before restoring
the retained original BPF implementation. Candidate descriptors stay owned;
`program.c` now loads attached programs with the same nonrepeating reference
handles as ordinary programs. Nothing on an ordinary source call reads these
records. The existing verifier checks the complete runtime and both source
implementations; no kernel change or verification-budget change is made.

The held request has finished one actual initializer and is paused before its
second direct call. Its entry reservation persists through that entire frame.
The publisher closes admission, observes the live holder and refuses both the
patch and late entry. After actual return the caller completes its reservation;
only a fresh zero scan permits publication. The two slots are the complete
supplied test entry inventory. They are not a CPU sample or general discovery
of Linux task/IRQ/NMI frames. Independent handover and real scheduling-boundary
production of complete inventories remain obligations.

Raw `results/rt-sha-switch-20261020-03/` retains both four-vCPU KVM boots,
full outputs, verifier logs, sources, commands, ordinary and batched timings,
and actual loaded code. It uses the same aa8331 L1 image and LLVM 18.1.3 as
steps 1/2. The [code extract](switch-code.csv) shows identical 1,120-byte BPF
instructions before binding, while bound and after inverse. Exactly five
of the 723 JIT bytes change at publication; all original JIT bytes return
after the inverse. Source bodies call the bound function directly, without
a lookup, counter or switching condition.

The [timings](switch-timings.csv) include actual runtime invocation and kernel
patching. Compiled forward publication has median 578.931 us; reverse has
median 511.010 us. These are shared-host observations, not latency bounds.
Closed intervals include deliberate held-call release and verification of
expected refusals; they do not measure an uncontrolled grace-period workload.

The [ordinary-call batches](switch-benchmarks.csv) contain 256 batches per
guest, 4,096 calls each, split equally between versions. Median elapsed time
per source call is 7.410 ns in the original BPF implementation and 7.869 ns
in the separately bound BPF implementation. Their difference is 0.459 ns
(about 6.2%); native medians are both 9.404 ns. Samples include the same
loop callback, source work and amortized root transport, with scheduling
outliers up to 24.062 ns/call in the compiled guest. This is not an isolated
proof of zero overhead. The existing function-replacement API adds a direct
jump at the target's prologue; binding directly at every caller instruction
and removing that residual cost remain performance work.

The first attempt retains a verifier refusal in the diagnostic delay callback:
the compiler's nested bounded-loop callback leaves an unknown scalar return
where bpf_loop requires zero or one. It executes no source request. The delay
needs only one atomic poll per callback, so the diagnostic now uses that direct
zero/one result with no nested loop. The Linux functions, runtime publication
protocol and verifier are unchanged. The passing second attempt establishes
the protocol separately from the third attempt's added cost/code observations.

This tests a code-only binding and compatible state layouts. Source registration
inverses, changed-layout publication, general executable-reference retirement
and after-handoff loading are not established by this finite execution.

The later [layout/detach analysis](layout-analysis.md) narrows the inverse
claim above: these original runs sampled source calls after the runtime
invocation returned. A deterministic two-CPU test then observed 32 wrong
versions while the inverse had reopened admission but deferred final file
release had not detached the link. The current runtime explicitly detaches
before descriptor close and admission release; the fresh focused test and
both API regressions run on the corrected L1 image. Historical timings and
code readbacks above remain measurements of their original image.
