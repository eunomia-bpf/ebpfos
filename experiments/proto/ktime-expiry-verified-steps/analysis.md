# Clock identity, validated samples and delayed output, 2026-10-12

Raw: `results/proto-ktime-expiry-20261012-preflight/`, `-01/`, `-02/`, `-03/`.
Preflight extracts one canonical function and shapes a native layout without
a guest. `-01` stops in host preparation. `-02` executes separate native and
compiled KVM controls. `-03` loads the exact accepted objects on the same image
for full named verification, without source execution. [attempts.csv](attempts.csv)
keeps these scopes separate; [measurements.csv](measurements.csv) retains
compiler shape, admission, verification work and completed observations.

The preceding prototype listed this function. Completed WK `163930Z` records
its loop rejection on 842 overlapping BusyBox paths. The declared-native stage
is read and respected; no import, registration or new KOperation is built.
WK's native-aware full ranking is still pending. The selected fixture's
admission is not a WK gain or a replaced BusyBox path.

The canonical body first checks its clocksource ID without entering the
sequence loop. It then waits for an even sequence, checks the ID again and
samples cycle base, time base, scaled nanoseconds, multiplier, shift and cap.
An unequal final sequence causes a fresh attempt. A matching sequence reaches
the signed minimum/maximum clamp and conversion, then the single output store.
Either ID failure returns false without that store. This differs from the
existing coarse-clock experiment, whose output writes precede validation.

The native body retains its PAUSE and compiler barriers. An observation clone
routes only its source reads through a controlled schedule and records its
output store. The BPF copy uses the same schedule through private checked
read adapters and the frozen, landed assembly plugin (four changes, zero
unmapped sites). There is no new low-level operation or native call supplying
a compiled answer. The first prototype attempt instead observed after
adding the wrapper, encountering its argument loads as unknown clock reads.
Its shape process aborts with `Unknown source global read`, before any BPF object
or guest. Observing the actual source before adding the wrapper repairs that
scope; the unchanged cut and the clock body need no alteration. This is the
existing wrapper-ordering trap, not a new compiler rule.

The cut redirects the failed-validation backedge to phase 1 and the still-odd
wait backedge to phase 2, with predecessor/spill stores before pending. The
initial transition into the odd loop is preserved. Re-entry into phase 2
must not replay the early ID check or sequence-begin load; phase 1 must start
a new sample attempt. The 216-byte existing cut record has 21 spills; its
output word makes the complete record 224 bytes. The README gives U the
exact cells, phases and return statuses. No encoding is refined.

Uncut admission returns -EINVAL for an infinite loop at instruction 30 after
128 processed instructions. The primitive and group admit at 436/501
processed instructions, 35/43 total and peak states, with the same 1,000,000
limit. Complete named logs check `expiry_step` and the sixteen-call group
independently. Accepted objects, translated/JIT lengths, image hashes and
verifier work match the original compact loads. Diagnostic log capacity alone
changes to retain names; no verification budget changes.

There are 420 schedules: 360 arithmetic cases and 60 wait/retry/ID cases.
For each, the original runs on the initial stable image and final stable
image, totaling 840 original-native calls. Their results and full input
preservation match a wider arithmetic model. The schedule clone's result
matches the original on the final stable image. Initial/final results differ
on 35 plans, showing why those snapshots are recorded separately. Scripted
reader schedules are not executions of a concurrent original writer; none
of these checks establishes SMP ordering or the complete seqlock protocol.

Each returning form completes all 420 schedules. In total 20,220 source
reads and 760 source writes match ordered native observations. Every pending
trace prefix matches; all 3,986 pending returns retain both result/output
sentinels. The single-step form executes 210 failed-validation edges and
3,550 odd-wait edges, with no output store at either edge. Complete input and
schedule state match native at completion. Early mismatch has only one ID
read; inside-retry mismatch exits without reading sample fields or validating
that last attempt. Successful conversion has exactly one output store after
its matching sequence check. Done and invalid-phase controls preserve the
entire completed record and source image. The uncut entry never executes.

Arithmetic cases include negative/zero/positive deltas, cap equality/excess,
zero and UINT32_MAX multipliers, shifts through 63 and unsigned cycle sum
wrap. Configured products and signed differences stay in range. Sequence
counts wrap through 32 bits under controlled schedules; these use private
clock-ID values rather than an installed hardware source. The independent
extract reconstructs every expected access/value, checks both source-edge
counts and distinguishes original stable calls from schedule comparisons.
Tables remain below 1 MB. These finite checks are evidence, not a proof.

The actual image is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM 18.1.3 targets BPF v3; KVM has four CPUs and 1 GiB. The existing dirty
image differs from pristine upstream and current WK L1. Its verifier/JIT and
limits are unchanged. Raw commands, selected IR, plugins, frozen relative
sources and guest output are compressed; canonical inputs/images are read in
place. Live pointer/output authority, writer ordering, contexts and compiled
runtime re-entry remain open. Next distinct candidate is `__region_intersects`,
subject to WK re-ranking and a check of existing measured questions.
