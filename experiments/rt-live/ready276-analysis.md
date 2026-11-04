# Link the two checked scheduler arrivals

**276 functions linked in place together (+2):234 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership stays69/1,012.
These are installed bindings, not observed executions.
[Functions and blank cost columns](../../archive/experiments/rt-live/ready276-data/functions.csv),
[modules](../../archive/experiments/rt-live/ready276-data/modules.csv), [intake](../../archive/experiments/rt-live/ready276-data/ready-intake.csv).

Consume every newly ready name from SCH's
[embedded-write handoff](../../archive/experiments/sch-file-link/embedded-writes-20261016/analysis.md):
entity_eligible and task_cputime_adjusted. The producer repairs checked packet
transport and derives helper-write coordinates through the actual fixed
embedded BTF argument. RT introduces no manual field grant or pointer trust.
All274 resident rows, triples and entry-site selections remain exact.
[Residents](../../archive/experiments/rt-live/ready276-data/retained-residents.csv), [candidates](../../archive/experiments/rt-live/ready276-data/candidates.csv).
Rebase only the two arrivals using the frozen C++ image/field/ABI/entry tools
against the existing execution image. Their744B and1,136B BPF text and source
write-authority tables remain identical. Section extraction uses a distinct
output ELF. [Rebase census](../../archive/experiments/rt-live/ready276-data/rebase-census.csv).

Raw:`results/rt-ready276-20261016-01/`. Three fresh four-vCPU/2GB KVM boots run
native Linux separately, normal switching and forced workload failure. The
common controller and cold manager derive capacity276 from the merged ready
snapshot. Both compiled arms independently admit/link/update/restore276 with
zero load, offered-cold, selected-cold or controller errors. One journal covers
the274 retained residents; the next switch point publishes all two arrivals
under one journal without waiting for the enclosing module. Rollback reverses
both journals. All274 duplicate observations retain their selected graphs.
[Arms](../../archive/experiments/rt-live/ready276-data/arms.csv), [journals](../../archive/experiments/rt-live/ready276-data/journals.csv),
[progress](../../archive/experiments/rt-live/ready276-data/progress.csv).

All4,404 entry-byte checks pass, including first/second direct-JMP targets,
invalid-arrival preservation, reverse rollback and native-byte restoration.
[Entry checks](../../archive/experiments/rt-live/ready276-data/entry-bytes.csv). Native completes two BusyBox
blocks, normal44 (two at276) and forced failure38 plus362 partial bytes.
Every complete body equals separate native; the partial tail is uncredited.
[Workload](../../archive/experiments/rt-live/ready276-data/workload.csv). State layouts stay in place. Stock
batch text patching precedes each stop-machine publication point; not all text
writes happen with CPUs stopped. Old graphs remain retained for suspended
frames. Full stack drain, physical retirement, source-effect undo, layout
migration and general later-snapshot same-name version updates remain open.

The actual JIT/native code census retains989 decoded instructions, including
bounded direct native callees. [Extents](../../archive/experiments/rt-live/ready276-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/ready276-data/instructions.csv), [calls](../../archive/experiments/rt-live/ready276-data/calls.csv).
The entity root is24 instructions/88B versus native4/18B; its vruntime helper
is189/707B versus32/109B. The cputime root is26/101B versus17/74B; its helper
is148/497B versus61/192B, with native spin-lock/unlock, slowpath and preemption
callees also retained. These are static extents, not executed instruction or
cycle counts. Both new source roots are inlined by native callers, so the
aligned direct-native-caller extract has zero rows; no caller edge or observed
stack is invented. [Caller extract](../../archive/experiments/rt-live/ready276-data/native-callers.csv).

The framework installs a direct entry JMP and resolves bindings only at the
cold switch point. Ordinary source calls gain no manager call, lock, atomic,
lookup, version check, ticket, counter or argument-frame adapter. Existing body
frames, argument packets and verifier-required checks remain. In particular,
inspection finds a dead private scalar-tail packet store after entity's call
has already recovered its direct arguments; its removal is subsequent compiler
work, not credited by this intake. No body instruction is removed here.

A stale host ABI fixture stopped before its intended controls because the
kernel comparator moved to function_contract.h. Point the fixture at that
shared header; all19 existing cases pass. The loaded f01585d73 comparator and
current comparator slice are equal. The original failure and repaired output
remain raw. [Host controls](../../archive/experiments/rt-live/ready276-data/abi-controls.csv). This changes no
ABI rule or kernel semantics.

Read-only inspection of refused pick_next_entity preserves the actual
pointer-result boundary. Native BTF returns sched_entity*, while its emitted
BTF represents the result as64-bit __ebpfos_address_result.
[Exact types](../../archive/experiments/rt-live/ready276-data/pointer-result.csv). A comparator can accept equal
pointer signatures, but activation additionally encounters the scalar-or-void
replace interface and stock global-function return restriction. All three
barriers remain; no scalar is reinterpreted as a pointer, no verifier rule is
relaxed, and RT does not load or activate this refused object.
[Source boundary](../../archive/experiments/rt-live/ready276-data/pointer-boundary.csv). Frozen actual-image
btf.c, verifier.c and function_contract.h, the refused producer object/IR,
read-only inspection source and receipts remain in raw/inputs.zip. This is host
source/type evidence, not a new negative pointer KVM experiment.

Per-function hits, return/state differentials, failed individual differentials
and median/tail costs remain unmeasured. All current cost cells are blank;
new timing samples0. Whole-workload equality is not per-function equivalence.
Prior EV observations keep their original cohorts. No new timing study,
whole-image batch, per-function activation code, new KOperation, private
kernel-object map, kernel/verifier/JIT change or budget change occurs here.

The loaded image is f01585d73f73ead1c9547527220aee29cec199fc, the retained
P native aggregate, with separate Linux7.1.8 build6 native oracle and frozen
LLVM18.1.3/BPFv4 source tools. The cold manager uses BPFv3. The historical
2,048-subprogram cap is unchanged; this is not pristine upstream256-budget
evidence. Current dirty kernel work is not part of this image or this step.

Selected manifest:`results/rt-ready276-20261016-01/current-functions.json.gz`.
Both new source triples remain under this run's artifacts;274 residents retain
prior RT-owned paths. Controller/manager are promoted to
`.build/rt-whole-scheduler-20261016-01/arrivals/ready276/`; the image stays
`results/rt-export-symbol-20261016-01/execution-image/`. Frozen tools, input
triples, sources and recipes remain in inputs.zip. Finished scratch retires
only after this analysis and extracts are pushed.

After feature9293141f4 and its extracts were pushed, retired finished
ready276 scratch (1,729 files/251,846,181 logical bytes) and preceding
ready274 verifier/guest-transport bulk (1,100 files/6,617,849 logical bytes).
The [inventory](../../archive/experiments/rt-live/ready276-data/retirement.csv) totals2,829 files/258,464,030
logical bytes, not measured filesystem reclamation. The complete per-file
plan preceded deletion. All276 selected triples, promoted controller/manager,
actual image, frozen source/code/control evidence and latest full276 KVM
output remain; two RT build roots. No execution or cost result changes.

After [packet cleanup](packet-cleanup-analysis.md) feature30321663a and extracts
were pushed, retired this run's superseded verifier/guest-transport bulk only:
1,108 files/7,582,336 logical bytes. [Successor inventory](../../archive/experiments/rt-live/packet-cleanup-data/retirement.csv).
Both arrivals' original triples, code/JIT/source/control and pointer-boundary
readbacks remain; successor raw retains the latest full276-entry KVM output.
