# Refused owner inverses preserve code and permit old-version re-entry

Separate native/eBPF KVM now checks a failed owner removal through actual code
re-entry and a final successful removal retry. All nine inverse refusals per
guest retain both registered routes, the published program reference and its
descriptor. Eight resumptions execute the unchanged old implementation through
both routes while its child's pending ticket and source state remain intact.
Both builds and all four guests pass; all 156 comparisons pass.

## The removal failure

The component remains original Linux `vm_stat_account`, operating on a private
full `mm_struct`. The outer compiled owner retains the replaceable parking
owner's implementation; management, parking and source retention are the
preceding verified workflow. No additional owner layer is introduced.

Each trial holds an actual old owner invocation after it has reserved its
child's pending entry. Publication and retirement refuse while that invocation
is active. After it returns, the outer owner closes admission and obtains a
fresh zero scan. The test then changes only the second published journal
record's `after.target` word. Actual registry cells, both routes, program code,
source object and candidate metadata remain unchanged.

`ebpfos_program_remove_effects` validates the current reference, closed binding
and scan under the execution writer. `ebpfos_effect_remove` validates every
inverse before changing cells. The first record matches; the second refuses
with `ESTALE`. The whole semantic control prefix is unchanged except for the
writer's normal generation advance. Both records remain published with two
applied registrations; the current reference remains published. A real
program-info query confirms its descriptor is still live.

C++ restores the exact journal word it deliberately changed. That is diagnostic
input restoration, not a product algorithm for reconstructing an unknown
journal or synthesizing an unavailable unregister operation. No component
object or pre-switch checkpoint is restored. The existing compiled C owner
then reopens the unchanged old binding; a duplicate reopen returns `EALREADY`.

Both actual entry routes select and reserve the retained old program under the
registered-entry writer. Each invokes the old compiled parking owner with a
load request for its already-published child. The child-reference load guard
returns `EBUSY` before loading or changing anything. Entry and exit markers
identify the same old implementation, and each outer execution ticket is
completed after its actual return. This establishes that both retained routes
are usable after the refused inverse; it does not add another source operation.
The full child control prefix, pending ticket, both accepted-input records and
complete accounting object are unchanged at all eight recovery observations
per trial.

The outer owner closes again, obtains a fresh scan and completes the usual
partial-publication rollback and successful replacement. The saved child ticket
then completes its unexecuted prelude through the new owner. At final shutdown,
a ninth invalid inverse also refuses. Restoring its exact word and taking a
fresh scan permits the same current-removal operation to succeed: both routes
are removed and the actual descriptor closes. The existing final checks confirm
an empty registry. Descriptor retirement during the eight switches continues
to preserve superseding registrations.

All policy operations remain C compiled through the project's passes into
verified eBPF. C++ prepares the fault input and transport and observes state;
Python orchestrates and reports. No runtime C change, new check, native bridge,
KOperation, kernel change or verifier-budget change was necessary. The negative
input is not a rejection of original Linux code and is never used as an
executable target.

## Actual KVM and complete comparisons

| Raw root under `results/` | Scope | Result |
|---|---|---|
| `rt-owner-effect-removal-20261013-01` | Nine inverse refusals, eight old-version resumptions, sixteen calls through retained routes, final current-removal retry | Native and compiled guests return zero |
| `rt-owner-effect-removal-regression-20261013-01` | Preceding owner-ledger publication and removal workflow | Native and compiled guests return zero |

Each guest uses four virtual CPUs and 1 GiB memory. The in-place image is
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`, reporting
Linux 7.1.8 #6 SMP PREEMPT. Clang/LLVM 18.1.3 uses the same retained compiler
passes, image and source providers as the preceding owner-ledger run. Exact
compiler/libbpf/image records and actual owner BTF contracts are retained in
[context](owner-effect-removal-context.csv) and
[contracts](owner-effect-removal-contracts.csv). The declared native set is
unchanged by this step. No whole-image batch runs here.

The admitted owner still has 2,126 instruction slots and 17 function records,
with 6,552 processed verifier instructions and the unchanged 1,000,000 limit.
Both original source provider objects are byte-identical to the preceding
baseline. Both management objects, both parking objects, both owner objects
and the independent runtime owner retain identical executable sections across
baseline, fresh regression and new run. See
[verifier logs extracted](owner-effect-removal-verifier.csv),
[actual metadata](owner-effect-removal-metadata.csv) and
[source objects](owner-effect-removal-providers.csv).

Each primary guest loads/closes/publishes nine owner programs, retains eight
held old calls, records 266 matching whole-call markers and returns 121 expected
lifetime, publication or occupied-child refusals. Nine inverse refusals, eight
reopened versions and sixteen re-entries have zero unexpected failures. The
existing eight partial-publication rollbacks remain correct. New evidence
includes 68 complete owner control observations and 64 complete child/input/
object observations, alongside 59 journal/registry observations, 35 preceding
owner observations and 16 child snapshots across successful replacement.

The accounting workflow still loads/closes 17 source components, publishes
16 times, completes 153 inputs through 354 original Linux calls and ends with
fields 226/13/17/144 in the complete 1,216-byte private object. All sixteen
private reply tickets remain correct. The additional owner invocations add
zero source calls or descriptor loads; their occupied errors are intentional.

[The extractor](extract_owner_effect_removal.py) passes 75 fresh complete
native/eBPF streams, 36 preceding owner-ledger streams, 31 unchanged complete
source/child histories and fourteen executable-section controls: 156 total.
It compares full owner and child prefixes, accepted input and full object
storage rather than selected counters. Actual FDs and program/map IDs remain
separate metadata; only descriptor fields are normalized in comparable control
prefixes. All 22 CSVs are below 1 MB; the largest is 652,727 bytes.

[Inverse states](owner-effect-removal-inverses.csv),
[recovery state](owner-effect-removal-recovery.csv),
[whole-call markers](owner-effect-removal-frames.csv),
[complete inputs](owner-effect-removal-inputs.csv) and
[comparisons](owner-effect-removal-differential.csv) retain the observations.
Both first builds and both KVM pairs pass without a counterexample or fixture
repair. The preceding baseline is `rt-owner-effects-20261013-01`; its own
published analysis remains unchanged.

## Timings and scope

| Median, microseconds, including transport and state observation | Native | Compiled |
|---|---:|---:|
| Refused current inverse/removal | 25.990 | 9.680 |
| Reopen unchanged old owner | 24.615 | 10.210 |
| Publish replacement owner | 24.300 | 7.570 |
| Retire detached old descriptor | 99.065 | 89.127 |
| Ordinary entry and accounting test operation | 87.700 | 160.419 |

[Every timing](owner-effect-removal-timings.csv) is retained. Reopen's median
uses the eight trials that reopen; the final removal has no reopen. Preparation
medians are 87.563 ms native and 96.572 ms compiled, including actual loads and
level-two verifier logging. These are finite test observations with scheduling,
state copies and test-run transport. They do not isolate inverse instruction
cost or support causal rankings against another run. Ordinary source calls have
no new switching or ledger work: every compared executable body is unchanged.

The test faults a cold journal word whose original value is known; it does not
establish recovery from real source registration failure, journal loss or owner
death. The scalar routes do not model timer deadlines, queued work, callbacks,
operations-table updaters or their closure. The writer inventory and typed
target set are supplied private inventories. This run changes no owned layout;
the previously verified allocator migration remains separate. The outer owner
stays fixed, and physical code/storage reclamation remains unproved.

BusyBox supplies the same 128 workload requests. Separately traced native
BusyBox activity remains in [trace data](owner-effect-removal-trace.csv), but
these are private component calls rather than live replacement of its kernel
execution path. Original admission gain and live replaced BusyBox-path gain
are both zero; the 80% goal remains open.

All raw output and work archives remain compressed under the two cited roots;
canonical IR, BTF and images are reused in place. No raw evidence is removed.
