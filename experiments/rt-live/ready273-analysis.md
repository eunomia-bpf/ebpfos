# Link the newly ready deadline-runqueue initializer

**273 functions linked in place together (+1):231 kernel/sched plus42 across
11 other source modules.** Canonical BusyBox membership remains69/1,012.
These are installed bindings, not measured execution counts.
[Every binding/cost column](../../archive/experiments/rt-live/ready273-data/functions.csv),
[modules](../../archive/experiments/rt-live/ready273-data/modules.csv), [intake](../../archive/experiments/rt-live/ready273-data/ready-intake.csv).

SCH's [checked-provider handoff](../../archive/experiments/sch-file-link/provider-abi-20261016/analysis.md)
has one new ready name, init_dl_rq. Consume it at the next arrival switch
without waiting for its enclosing module. Preserve every selected row of
RT's272-function snapshot, including optimized/reordered resident graphs.
The producer's other preparation/load refusals remain refused; they receive
no installation credit. [Exact residents](../../archive/experiments/rt-live/ready273-data/retained-residents.csv),
[candidate](../../archive/experiments/rt-live/ready273-data/candidates.csv). Rebase the new object through the
frozen C++ image/field/ABI/entry tools to the existing RT execution image.
Executable text and source-authority bytes remain identical to the producer's
input. No manually added object trust, field write, lifetime or context fact,
source-function adapter or activation case. [Rebase](../../archive/experiments/rt-live/ready273-data/rebase-census.csv).

Raw:`results/rt-ready273-20261016-01/`. Three fresh four-vCPU/2GB KVM boots run
native Linux separately, normal activation and forced workload failure.
Both compiled arms freshly admit/link273, keep273 active together and restore
all273. Load, offered-cold, selected-cold and controller errors are zero.
The initial272 use the unchanged234-entry journal capacity as234+38; the
single newly completed arrival has one subsequent journal/publication point.
All272 duplicate resident observations preserve the selected objects.
[Arms](../../archive/experiments/rt-live/ready273-data/arms.csv), [journals](../../archive/experiments/rt-live/ready273-data/journals.csv),
[progress](../../archive/experiments/rt-live/ready273-data/progress.csv).

All5,766 entry-byte checks pass: actual direct-JMP targets for both loaded
versions, invalid-wave preservation, reverse rollback and native restoration.
[Bytes](../../archive/experiments/rt-live/ready273-data/entry-bytes.csv). Native completes two BusyBox blocks;
normal completes38, including two with273 installed; forced failure completes
34 plus279 partial bytes. Every complete body equals separate native Linux;
the partial tail is not credited. [Workload](../../archive/experiments/rt-live/ready273-data/workload.csv).
Existing scheduling state/layouts remain in place. Stock text patching and
the following stop-machine publication point remain unchanged; this is not
a claim that all patch writes occur with CPUs stopped. Old graphs remain
retained for suspended frames. Full stack drain, physical retirement, source
effect undo and layout migration remain open.

init_dl_rq is called from scheduler initialization in core.c. Installing its
entry while BusyBox runs does not establish that it executes in that window.
The complete oracle machine-code scan finds zero aligned direct edges to
this root; the actual sched_init bodies are separately dumped without
inventing an edge. The reporting reader initially asserted on this valid
empty result after all three KVM arms had passed. Its generic correction
writes a header-only caller CSV while keeping nonempty body-dump assertions.
The original reader, stop receipt and correction are retained; only the
reader is rerun, with no new execution or timing. [Caller census](../../archive/experiments/rt-live/ready273-data/native-callers.csv).
Per-function hits, return/state differentials, failed individual differentials
and median/tail costs remain unmeasured. Cost columns stay blank and new timing
samples are zero. Whole-workload equality proves neither individual execution
nor full state equivalence. EV267's prior observations keep their own cohort.

The dumps contain209 decoded instructions across new JIT bodies, native
bodies and the actual execution image. [Every instruction](../../archive/experiments/rt-live/ready273-data/instructions.csv),
[extents](../../archive/experiments/rt-live/ready273-data/code-counts.csv), [transfers](../../archive/experiments/rt-live/ready273-data/calls.csv).
All117 JIT instructions are individually classified, including source work,
without treating a whole helper as framework overhead.
[Instruction attribution](../../archive/experiments/rt-live/ready273-data/instruction-attribution.csv),
[category counts](../../archive/experiments/rt-live/ready273-data/attribution-counts.csv).

| Body | Compiled JIT | Native |
|---|---:|---:|
| init_dl_rq |21 /102B|13 /51B|
| init_dl_rq_bw_ratio |96 /319B|33 /130B|

The root's21 instructions comprise four landing/padding instructions, two
frame instructions, two null-check instructions/one cold terminal, nine source
stores, one direct compiled-local call, leave and ret. Native has endbr/nop,
one shared zero register, the same nine stores and a tail jump. This accounts
for the eight-instruction static difference: four extra entry/frame instructions,
three null-check/terminal instructions, two return instructions, and one fewer
zero-materialization instruction. The JIT immediate stores are wider encodings
than native register stores. No argument copy or manager invocation is added.

The helper's96 comprise four landing/padding/two frame instructions, two return
instructions, three global-address materializations,24 probe-check/zero-path
instructions, four object-null-check/two terminal instructions, eight division
zero-guard/path instructions, eight division save/restores, six division register
transfers and33 source arithmetic/dataflow/control instructions. Native has one
nop/one ret and31 source instructions. The residual source instruction selection
and block sharing differ; this is a static categorized comparison, not a unique
one-to-one semantic alignment or a dynamic instruction/latency count.

The24 probe instructions are three eight-instruction address-check/zero-path
sequences around three static scalar-global load sites. The producer's typed
live globals are real kernel objects, not private maps, but the actual VARs
refer to __btf_global_storage_21 struct views. The verifier records ordinary
ptr___btf_global_storage_21 and the stock x86 probe-load emitter checks the
kernel address range. The native helper uses RIP-relative scalar loads.
U/P handoff: a checked scalar read representation is missing for these
struct-wrapped original VARs. Stock non-struct VAR binding uses bounded
read-only PTR_TO_MEM; the current image exposes the wrapper instead. Preserve
native identity, exact allocation/width and all write/type checks when repairing
that representation. This observation grants no pointer trust and does not
justify deleting stock probe checks. The source/compiler/verifier/JIT excerpts
are retained in inputs.zip. No JIT, verifier, bytecode or native body is patched.

The linking framework is unchanged: original entry sites use a direct five-byte
JMP; the new root's helper call resolves directly within its verified graph.
No program-run wrapper, manager call, lock, atomic, table lookup, version check,
ticket or counter enters the source call path. Existing generated frames,
checks, division lowering and global-load work remain. **No instruction removal
or performance improvement is claimed by this intake.** General later-snapshot
version updates remain open; existing names are deduplicated at intake.

The controller, manager and actual image are the preceding
[independent-export step's](export-symbol-analysis.md) operational inputs:
kernel f01585d73, retained incrementally linked P native aggregate,
LLVM/Clang/LLD18.1.3, Linux7.1.8 build6 and BPFv4. The historical2,048-subprogram
cap is unchanged; this is not pristine upstream256-budget evidence. No new
compiler rule, kernel/verifier extension, budget, capacity or KOperation is
introduced. The only product change is the empty-direct-caller report fix.
The frozen1,012-name path CSV reproduces all prior69 membership flags;
init_dl_rq is not a new canonical BusyBox member.

Selected manifest:`results/rt-ready273-20261016-01/current-functions.json.gz`.
Its new object/IR/authority triple remains under this run's artifacts;272
resident triples keep their exact prior RT-owned paths. Actual image remains
`results/rt-export-symbol-20261016-01/execution-image/`; controller remains
`.build/rt-whole-scheduler-20261016-01/arrivals/controller-symbol-exports`.

After feature76c0e532b and its extracts were pushed, retired the finished
ready273 scratch (1,698 files/248,447,751 logical bytes) and the preceding
ready272 verifier/transport bulk (1,094 files/6,683,044 logical bytes).
The [retirement inventory](../../archive/experiments/rt-live/ready273-data/retirement.csv) totals2,792 files/
255,130,795 logical bytes, not measured filesystem reclamation. A complete
per-file plan preceded deletion. All273 selected object/IR/authority triples,
operational image/controller/manager, code/control/source evidence and this
latest complete KVM output remain; two RT build roots remain. No active input
was removed and no execution/count/performance claim changes.

After the successor [single-journal step](single-journal-analysis.md) and its
extracts were pushed, retired this run's superseded verifier/guest-transport
bulk:1,098 files/6,701,573 logical bytes, with a complete plan written first.
[Successor inventory](../../archive/experiments/rt-live/single-journal-data/retirement.csv). Exact selected
triples, actual JIT/code, source/controls and compact KVM receipts remain;
latest complete raw KVM output is now
`results/rt-single-journal-20261016-01/kvm/`. Retired deep guest transport
replay is unavailable; no binding, workload or performance result changes.
