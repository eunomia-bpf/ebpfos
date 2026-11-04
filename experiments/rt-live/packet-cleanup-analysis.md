# Remove obsolete private argument packets after linking

**276 functions linked in place together:234 kernel/sched plus42 across11
other modules; canonical BusyBox membership69/1,012.** Count is unchanged.
One selected function now uses the cleaned compiled graph; all275 unaffected
resident selections retain their exact rows and artifacts.
[Functions and cost columns](../../archive/experiments/rt-live/packet-cleanup-data/functions.csv),
[modules](../../archive/experiments/rt-live/packet-cleanup-data/modules.csv), [residents](../../archive/experiments/rt-live/packet-cleanup-data/retained-residents.csv).

The actual entity_eligible JIT contained `sub $0x8,%rsp` and
`mov %rdi,-0x8(%rbp)` for a private scalar-tail argument packet. The linker had
already proved that packet private and restored the original SSA pointer as
a direct argument to vruntime_eligible. Nothing read the packet afterwards.
Run ordinary LLVM SROA with CFG preservation and dead-code elimination on
callers affected by that existing proof. This common compiler join applies
without source-function names, adapters, configuration or activation changes.
It runs before final source-write analysis and ELF emission. No argument,
record, pointer/nullability, write-authority or verifier check is removed.
[Compiler rule](../../tools/componentizer/component_link/packet_import.h),
[host controls](../../archive/experiments/rt-live/packet-cleanup-data/host-controls.csv).

Replay the actual producer's saved pre-import library and compiled provider
through all remaining publication, bounds, nullable-use, load-root, emitted
ABI and field stages, with the same explicit image environment. The baseline
reproduces the selected744-byte BPF text and authority exactly. The candidate
has736B text; authority remains identical and is derived from its own final
IR. Both native-entry ABI checks pass. Every existing helper machine byte
remains equal after loading. [Cleanup](../../archive/experiments/rt-live/packet-cleanup-data/cleanup.csv).
The producer input is SCH's embedded-write handoff; the actual execution image
remains the retained f01585d73f73ead1c9547527220aee29cec199fc aggregate.

The new host suite checks24 valid argument shapes, both32/64-bit scalars,
2–5 source arguments and register/packet pointer placements, with actual
provider writes checked in6,192 before/after native host comparisons. Eight
non-private or invalid inputs retain refusal on both compilers: volatile and
atomic stores, a packet read, capture, repeated store, arbitrary address bits,
runtime function address and absent source ABI. An already-direct import
retains its packet because this join cleanup does not run. All66 outcomes
pass. These are host controls, not KVM executions or a proof of all inputs.
[Summary](../../archive/experiments/rt-live/packet-cleanup-data/host-summary.csv). The common-header ordinary unit linker also builds and its actual entity/provider
join verifies with the obsolete packet absent. A legacy suite invocation stops
at its missing required --previous-linker argument, before executing any case;
it receives no test credit. [Actual unit join](../../archive/experiments/rt-live/packet-cleanup-data/unit-join.csv).
The first isolated build
omitted sibling debug_linkage.h; the first pipeline replay omitted
EBPFOS_TYPE_BTF. These setup failures remain raw; the complete same-pin source closure
and original environment repair preparation without changing compiler rules.
[Setup failures](../../archive/experiments/rt-live/packet-cleanup-data/preparation-failures.csv).

Raw:`results/rt-packet-cleanup-20261016-01/`. Three fresh four-vCPU/2GB KVM
boots run separate native Linux, normal switching and forced workload failure.
The existing generic276-entry controller/manager independently loads both
versions, publishes all276 together under one journal, updates the selected
entity graph, and restores all276. Load, offered-cold, selected-cold and
controller errors are zero. All2,760 actual entry-byte checks pass.
[Arms](../../archive/experiments/rt-live/packet-cleanup-data/arms.csv), [journal](../../archive/experiments/rt-live/packet-cleanup-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/packet-cleanup-data/entry-bytes.csv).
Native completes two BusyBox blocks; normal38, including two at276; forced35
plus299 partial bytes. Every complete body equals native; the partial tail is
uncredited. [Workload](../../archive/experiments/rt-live/packet-cleanup-data/workload.csv).

The loaded root falls **24→22 instructions,88→77B**: exactly the dead packet
reservation and store disappear. Its189-instruction/707B helper is byte-for-
byte unchanged. The native root remains4/18B, with a32/109B helper. All496
before/after/native/execution-native decoded instructions are retained and
individually attributed. [Every instruction](../../archive/experiments/rt-live/packet-cleanup-data/instructions.csv),
[attribution](../../archive/experiments/rt-live/packet-cleanup-data/instruction-attribution.csv),
[static comparison](../../archive/experiments/rt-live/packet-cleanup-data/path-comparison.csv).

| Remaining static excess over native | Root | Helper |
|---|---:|---:|
| Landing pads, frame, saved registers and return |6|15|
| Nullable-object terminal guard |3|3|
| Untrusted-read range/zero paths |9|80|
| Spills and reloads |0|4|
| Scalar control and register copies |0|6|
| Wide arithmetic and comparison |0|49|

Both implementations perform one root field read and nine helper field reads;
there is no additional global-table load or native boundary call here. Native
combines some field reads with compare/sub instructions. The helper's source
uses signed128-bit multiplication and comparison. Native uses full-width IMUL
and flags; BPF lowers this into limb multiplies/sign handling and additional
copies, with four spill/reload instructions. The remaining read checks follow
untrusted pointer contracts; a non-null guard establishes no pointer trust.
These instructions cannot simply be deleted. This step removes the observed
dead storage; it does not solve the wide-arithmetic representation, stock JIT
frame generation or checked-read contract. No custom JIT, new KOperation,
forged trust, bytecode-hiding rewrite or verifier relaxation is introduced.

Static totals include mutually exclusive branches and cold terminals. They
are not executed path counts or measured nanoseconds, and hundreds of static
instructions do not by themselves explain a recorded latency gap. The installed native entry retains the existing one5-byte direct JMP
(`binding_jump_instructions=1` in the function extract), outside the JIT body
extents above. Actual patch bytes and targets are in the entry-byte extract.
This is still an additional entry transfer, not zero added instructions. Direct
binding still resolves once on the switch path; the ordinary call path gains
no manager, program-run wrapper, lock, atomic, lookup, ticket, counter or
version check. The internal helper is a direct compiled call; native tail-
jumps from the root. [Transfers](../../archive/experiments/rt-live/packet-cleanup-data/calls.csv).

There are zero aligned direct native callers of entity_eligible: native callers
inline its source wrapper. The complete surviving native yield_task_fair
source-caller dump is also retained for both images, separately labelled as
an inlined source relationship, not a direct edge or observed stack.
[Caller relationship](../../archive/experiments/rt-live/packet-cleanup-data/source-callers.csv),
[direct caller extract](../../archive/experiments/rt-live/packet-cleanup-data/native-callers.csv). Source locations
come from the frozen loaded kernel's fair.c. Installed bindings do not prove
that every selected function executed. Per-function hits, state/return
comparisons, failed individual differentials and median/tail costs remain
unmeasured; every cost column stays blank, timing samples0. No timing study or
whole-image batch runs here. Prior EV cohorts are not promoted to276.

Kernel state/layout stays in place. Stock batch text patching precedes the
stop-machine publication point; not all text writes happen with CPUs stopped.
Published old graphs remain retained for suspended frames. Full stack drain,
physical retirement, effect undo/layout migration and general later-snapshot
same-name updates remain open. This uses the existing paired-generation update.

Actual tools are frozen LLVM18.1.3/BPFv4 source emission and the existing
BPFv3 cold manager. Native oracle is separate Linux7.1.8 build6. The historical
2,048-subprogram cap is unchanged, not pristine upstream256-budget evidence.
No kernel/verifier/budget/source-function contract changes. Current dirty
kernel work is not part of the loaded image.

Selected manifest:`results/rt-packet-cleanup-20261016-01/current-functions.json.gz`.
The cleaned source triple is retained under this run's artifacts;275 other
selections retain prior paths. The unchanged controller/manager stay under
`.build/rt-whole-scheduler-20261016-01/arrivals/ready276/`; actual image stays
`results/rt-export-symbol-20261016-01/execution-image/`. Frozen before/after
compiler source trees/binaries, producer inputs/provider, unchanged pipeline
tools, both emitted graphs, control/recipe sources and kernel source are in
inputs.zip. Finished scratch retires only after analysis and extracts are pushed.

After feature30321663a and extracts were pushed, retired finished packet-cleanup
scratch (4,341 files/296,749,205 logical bytes) and superseded ready276
verifier/guest-transport bulk (1,108 files/7,582,336 logical bytes). The
[inventory](../../archive/experiments/rt-live/packet-cleanup-data/retirement.csv) totals5,449 files/304,331,541
logical bytes, not measured filesystem reclamation. The complete per-file
plan preceded deletion. All276 selected triples, the unchanged promoted
controller/manager, actual image, frozen source/code/control archives and this
latest complete KVM output remain; two RT build roots. No result changes.

After the [resident-rebind successor](rebind-analysis.md) and its extracts were
pushed in f5a9a0363, its prior-inventory cleanup removed this run's superseded
verifier/guest-transport bulk:1,106 files/7,421,100 logical bytes. Selected
artifacts, source/code/control archives and key CSVs remain. The successor
keeps the latest full KVM output. No result changes.
