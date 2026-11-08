# Accepted allocator inputs across independent loading and migration

The compiled runtime's existing arrival protocol now runs with independently
loaded allocator versions, generated layout migration and descriptor retirement.
Separate native/eBPF KVM matches **144 accepted/completed operations, 304 original
Linux source calls and eight publications** under acknowledged BusyBox work.
Inputs survive cancellation and partial publication; delayed commands cannot
consume or complete a reused record. Live BusyBox-path replacement remains zero.

## Component and change

The [allocator selection](pcpu-analysis.md) and [independent layout step](loaded-layout-analysis.md)
remain the basis: WK admits the closure of original Linux `pcpu_block_update`,
which maintains live allocator hints used by real per-CPU allocation callers.
One private owned record changes from 32 to 40 bytes by adding a default-zero
prefix; all eight original fields move together. The C++ BTF generator emits
forward and checked reverse migration again. Each independently loaded object
contains its typed entry, original Linux member and diagnostic wait callback.
The two component objects are byte-identical to the previous layout run.

This step compiles the existing product [`arrival.c`](../../runtime/link/compiled/arrival.c)
into the C manager alongside loading, quiescence, effects and migration. Two
stable operation records retain the operation number, two scalar free-area
arguments, acceptance and claimant. They contain no old object pointer or
partially executed source continuation. Each record has a fixed execution-slot
association supplied by the fixture. The accepted input remains outside the
owned type whose layout changes.

The manager accepts inputs under the same inventory writer as publication.
`arrival_begin_bound` checks the saved acceptance and claims that operation
together with its pending segment in the published version. Completion checks
the claimant retained by that entry; occupied records refuse replacement.
The C++ controller supplies requests, invokes the actual selected program and
observes results. ELF/BTF/map preparation remains bootstrap C++; the loading,
acceptance, dispatch, copying, publication, inverse and descriptor-close policies
execute as compiled eBPF. Source calls access their typed owned maps directly.
No policy lookup or counter is added inside either Linux source call.

The two journal entries remain runtime descriptors for the direct source call
sites. This Linux helper registers no callback, timer or work item. Source
registration/producer discovery, real caller/context closure and live entry
binding remain open. No KOperation, native-set entry, kernel or verifier change,
native routing bridge or whole-image batch is introduced.

## Differential execution

[Run 01](../../results/rt-loaded-arrivals-20261013-01/) executes native and compiled
modes sequentially in separate four-CPU, 1-GB KVM guests. The native mode uses the
same C policies with native syscall adapters and original x86 Linux source bodies;
it loads the BPF images for the descriptor baseline and executes no compiled
source entry. Both guests read the existing fixture-free L1 image in place,
Linux 7.1.8 / Clang-LLD 18.1.3, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained runtime compiler stages are restored completely. This is the older
RT image, distinct from the latest native-set registration image.

In each of eight trials, an actual old source syscall holds between its two
Linux calls. A future operation is accepted before candidate loading. Loading
preserves its complete record. Closing entry parks its saved acceptance, and
publication refuses while the old segment remains. Releasing and joining the
old syscall retains completed source work; only then can migration begin.

Copying reserves the writer. Acceptance of a second operation returns EAGAIN
without changing its record: it has not yet been accepted. Cancelling the actual
copy leaves entry closed and permits retry. Both accepted operations then remain
waiting through a generated reverse-domain refusal on alternate trials and
through a deliberately damaged second export's partial-publication rollback.
The fixture checks complete records against saved post-acceptance records and
independent expected operation/argument values; no earlier source snapshot is
restored by rollback.

Successful migration publishes the new code and type in one epoch. The first
accepted operation claims a pending segment in that version. A fresh scan retires
the old descriptor while that new pending segment remains valid. Its saved input
then runs in the new version, completes once and releases the holder. The second
accepted operation follows. Sixteen acknowledged BusyBox requests per trial also
use acceptance and bound dispatch. Every reuse is followed by delayed commands:
the old acceptance and old claimant refuse without changing the new record,
slot or completed-source count. The old claimant also refuses after the successor
has entered the executing state, before its source invocation.

| Run 01, each guest | Result |
|---|---:|
| Independent loads / layout publications | 9 / 8 |
| Accepted / completed operations | 144 / 144 |
| Completed source calls / observations | 304 / 152 |
| Complete arrival / policy / effect / migration observations | 784 / 57 / 42 / 36 |
| Actual old-call in-flight observations | 24 |
| Cancelled copies / partial-publication rollbacks / reverse refusals | 8 / 8 / 4 |
| Delayed entries / delayed completions refused | 142 / 284 |
| Occupied or duplicate operations refused | 432 |
| Acceptance deferred during copying / accepted entries refused while closed | 8 / 8 |
| Waiting operations entering the new version | 16 |
| Removed journals / closed descriptors / stale releases after descriptor reuse | 9 / 9 / 7 |
| Stale-token or wrong-reference migration commands refused | 32 |
| Failed BTF loads preserving ownership / failures | 9 / 0 |

[Results](loaded-arrivals-results.csv), [source states](loaded-arrivals-cases.csv),
[complete arrivals](loaded-arrivals-arrivals.csv), [policy](loaded-arrivals-policy.csv),
[complete journals](loaded-arrivals-effects.csv), [owned storage and transactions](loaded-arrivals-migrations.csv)
and [actual in-flight calls](loaded-arrivals-inflight.csv) retain the small data.
All corresponding complete streams match byte for byte between separate guests.
The extractor also checks external input values, unique acceptance/completion
multiplicity and the claimed segment's published version. Numeric descriptor
and program identities remain separately observed in [program metadata](loaded-arrivals-programs.csv).

[Default-layout regression](../../results/rt-loaded-arrival-regression-20261013-01/)
rebuilds without arrivals. Its preceding source, policy, effect, migration and
in-flight streams still match between separate guests: nine loads, eight layout
publications, 272 source calls, eight cancellations and eight publication
rollbacks. Its complete source, policy, in-flight, effect and migration streams
also match the preceding `rt-loaded-layout-20261013-05` compiled run exactly.
Both component objects match the arrival-enabled run. The optional protocol
adds no fields or calls to that mode. The
controller preserves its original ordinary timing boundary outside source
output. Both runs retain compressed raw/build work; no canonical IR, BTF or
image is copied.

The first extraction incorrectly treated the holder mask as a count of one.
The actual pending-entry bit is four in `drain.h`; the raw claimed records have
that bit and the matching publication. Correcting the report check required no
runtime, object or guest rerun. The extraction diagnostic is retained with run 01.

## Admission, cost and limits

[Verifier CSV](loaded-arrivals-verifier.csv): the extended manager processes
7,749 instructions, old/new components 645/757, with the unchanged 1,000,000
limit. The components retain four functions and stack depths 24+0+0+0. Their
direct calls and original source memory accesses are unchanged. The complete
compiler/image description and fresh migration schema are retained in
[context](loaded-arrivals-context.csv) and [schema](loaded-arrivals-schema.csv).

[Native/compiled median timings](loaded-arrivals-measurements.csv): loading
8.880/3.513 ms, generated copy plus publication 0.655/4.856 µs, old retirement
90.761/74.577 µs. The full closed-entry window is 338.003/454.644 µs, including
the deliberately held old call, repeated refusals, two abort paths, input retry,
full-state observations and old-call release/join. Loading precedes closing.
These eight samples do not isolate instruction patching or establish a causal
speed advantage. [All switch samples](loaded-arrivals-timings.csv) remain.

[Ordinary accepted-operation medians](loaded-arrivals-ordinary.csv) are
27.065/53.907 µs. This interval includes acceptance, delayed/duplicate-command
controls, multiple manager invocations, complete record/slot observations and
CSV writes, two source calls, completion and holder release. It is a diagnostic
entry cost; zero total overhead is not established. The ordinary Linux bodies
themselves carry no switching lookup or accounting.

[Filtered Linux traces](loaded-arrivals-trace.csv) measure actual allocator
activity during BusyBox work: 7,227/9,083 native/compiled-guest kernel calls,
without recorded trace loss. The `busybox` task alone accounts for 4,689/6,272;
task-level counts remain separate. These are distinct from the 304 private source calls.
Those native Linux callers establish path relevance, not compiled syscall
routing. The replaceable share of live BusyBox paths remains unchanged at zero.
Private object and operation membership are supplied explicitly. Both inactive
storage allocations stay resident. General object/alias/producer discovery,
source restart continuations, independent cross-program direct-call patching,
compiled ELF/BTF preparation after handoff and physical reclamation remain open.
These finite schedules establish no whole-kernel or all-interleavings proof.
