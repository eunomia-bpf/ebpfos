# Refresh the scheduler ABI frontier and link its passing arrival

**359 functions linked in place together (+1):256 scheduler (+1),103 other
functions;134/1,012 canonical BusyBox members unchanged.** cpupri_find passes
full-graph verification and links at the next switch point. All358 prior names
remain, with their artifact triples and entry sites unchanged.
[Functions](../../archive/experiments/rt-live/abi-frontier-data/functions.csv),[modules](../../archive/experiments/rt-live/abi-frontier-data/modules.csv).

RT selects all13 own-admitted scheduler functions in the completed WK234507
ABI/emission classes:12 native-entry ABI selection refusals and cpupri_find's
opaque emission refusal. This is a scoped runtime cut, with no whole-image batch
or wait for another workstream. The first replay retains all13 real failures. Its
register exporter predates the already committed residual-packet rule and still
refuses cpupri_find with compiler_packet_remains. Reusing the tested exporter
from RT's packet-registers step removes that stale compiler gate. This is reuse
of an existing generic rule, not a new verifier extension or source-admission
gain. The source packet is restored to three native registers, with one residual
private alloca retained and reported rather than hidden. All original consumers,
typed stores, lifetime/bounds and native callable checks still apply.

The preparation driver previously replaced nested structured refusals with
emit:1. It now preserves the compiler's actual selected-root/dependency report
as a diagnostic field while keeping the old status/stage/reason and refusal.
Seven host reader controls pass. The final13-root rerun emits1/refuses12;11 formerly
opaque refusals now include structured compiler details, and the twelfth already
names its native result-contract refusal. The accepted object, field table and
IR are byte-identical before/after the diagnostic-reader change.
[Preparation](../../archive/experiments/rt-live/abi-frontier-data/preparation.csv),
[reporting controls](../../archive/experiments/rt-live/abi-frontier-data/diagnostic-controls.csv).

The remaining12 stop at native register limit2, missing/ambiguous native
identity4, logical argument layout3, used-pointer/scalar transport1, physical
result register1 and emitted native result contract1. These are compiler/native
entry obligations, not12 verifier rejections. No callback gains, weak pointer
reinterpretation, fabricated provider or renamed substitute are credited.
P/U/V retain the actual ABI/type/result work; RT's reporting fix exposes it.

Separate native, normal and forced-workload-failure four-CPU/2GiB KVM guests
pass. Each compiled arm publishes358 residents in its first journal and the
single newly verified arrival in its second journal, then reaches359 active
together and restores every359 entry. Load, cold and runtime errors are zero.
All5738 entry-byte checks match actual native locations and dumped JIT targets.
Native completes2 BusyBox blocks, normal62 including2 at359 active, and forced
failure57 plus42 partial-tail bytes. All complete bodies equal native; partial
tails receive no complete-block credit. The injected failure triggers successful
rollback and receives no successful-workload credit.
[Arms](../../archive/experiments/rt-live/abi-frontier-data/arms.csv),[journals](../../archive/experiments/rt-live/abi-frontier-data/journals.csv),
[progress](../../archive/experiments/rt-live/abi-frontier-data/progress.csv),[entry bytes](../../archive/experiments/rt-live/abi-frontier-data/entry-bytes.csv),
[workload](../../archive/experiments/rt-live/abi-frontier-data/workload.csv),
[every358 retained triple](../../archive/experiments/rt-live/abi-frontier-data/retained-triples.csv),
[arrival loads](../../archive/experiments/rt-live/abi-frontier-data/arrival-loads.csv).

All358 resident object/IR/field triples and entry sites remain exact. Both copies
of cpupri_find pass full-graph replacement-context verification at686 processed
instructions under the unchanged1,000,000 limit, in both compiled arms. Ordinary
callers use the existing switch-time-resolved direct jump; no per-call controller,
lock, atomic, counter, table lookup, argument adapter or bpf_prog_run is added.
The cold runtime is built automatically for the359 distinct offered names.
The12 refused preparations stay native and never issue a load or cold request.

Actual guest JIT dumps and execution/native ELF readback retain593 decoded
instruction rows. cpupri_find's native entry is a4-instruction/16-byte tail
forwarder to the97-instruction/315-byte cpupri_find_fitness. Comparing only
that forwarder with the55-instruction JIT root would hide both complete paths.
The compiled callable graph has7 bodies/391 instructions/1372 bytes versus
2 native bodies/101 instructions/331 bytes:290 more static instructions, not
a dynamic call price. No aligned direct native caller to the cpupri_find entry
is found; this is not an observed execution hit.

The complete listing and per-instruction origin annotations retain stock JIT
landing/padding; frame/saves/returns; compiler packet/context initialization;
two loop grouping levels plus callback argument/context transport and stock
inlined bpf_loop control; source step arithmetic/loads/stores/guards with compiler
state/spills; readonly helper NULL checks and stock probe-memory address filters.
These categories identify the remaining work but are not an exhaustive
one-to-one equivalence proof or an exact split of source versus additional
instructions inside the shared step body. No instruction is reported removed.
[Graph sizes](../../archive/experiments/rt-live/abi-frontier-data/code-summary.csv),
[every body](../../archive/experiments/rt-live/abi-frontier-data/code-code-counts.csv),
[all instructions](../../archive/experiments/rt-live/abi-frontier-data/code-instructions.csv),
[origins](../../archive/experiments/rt-live/abi-frontier-data/instruction-origins.csv),
[transfers](../../archive/experiments/rt-live/abi-frontier-data/code-calls.csv),
[caller readback](../../archive/experiments/rt-live/abi-frontier-data/code-native-callers.csv).

No timing study runs. Per-function execution hits, result/state differential
counts and median/tail costs remain unmeasured; cells stay empty. Equal complete
BusyBox output, checked entry bytes and admission do not establish individual
source execution or whole-kernel equivalence. The existing loop lowering,
readonly load checks and stock probe filters remain, and this intake removes no
hot instruction. A within-few-nanoseconds performance target is not established.

The three guests use the unchanged aa83 boot image/8518 registered interfaces,
Linux7.1.8 build6, LLVM/Clang18.1.3/BPFv4 source objects and BPFv3 cold manager.
The historical L1/verifier extensions and2048-subprogram ceiling remain distinct
from upstream256. No kernel/verifier/JIT/cache/interpreter/KOperation/budget
change is introduced. Actual userspace preparation reuses the retained mixed
catalog SDK, current entry reader/exporter and archived source-producing ELF
2c41a879a1ea; the source units come from the completed4dd5/aeda WK census.
This is not a claim all preparation tools come from latest main. The runtime
and oracle share the same actual Linux image, launched separately.
[Images](../../archive/experiments/rt-live/abi-frontier-data/images.csv),
[input identities](../../archive/experiments/rt-live/abi-frontier-data/input-identities.csv),
[tools](../../archive/experiments/rt-live/abi-frontier-data/tools.csv),
[retained dependencies](../../archive/experiments/rt-live/abi-frontier-data/dependencies.csv).

Publication keeps the existing text-poke/ftrace CPU synchronization followed by
stop-machine publication per journal transition. Text writes do not all happen
with CPUs stopped. Task/runqueue layouts remain unchanged; old graphs remain
pinned for suspended frames. Full scheduler-frame drain, physical reclamation,
source-effect undo and live-layout migration remain open. Immutable internal
compiled calls need caller re-emission to select another graph.

The first host machine-code readback ran before the common collector created
the selected manifest. Its FileNotFoundError is retained; only host readback is
repeated after extraction, with no guest or verdict changed. A second host
preparation repeat reused a non-idempotent source-unit symlink directory and
raised FileExistsError before emission for all13 rows. Those are setup failures,
not new compiler/verifier refusals. A fresh owned directory reproduces1 emission
and12 actual refusals with the same accepted triple.
[Diagnostic](../../archive/experiments/rt-live/abi-frontier-data/diagnostics.csv).

Raw:results/rt-abi-frontier-20261017-01/, with prepare/,packet-prepare/ and
final-prepare-2/ retaining initial/corrected compiler reports; the failed
repeat remains in final-prepare/, kvm/ retaining all
three guest outputs and code/ plus code-focus/ retaining actual assembly/binaries.
inputs.zip retains exact tools/source/runtime, the accepted complete graph and
recorded scripts, while referencing retained canonical SDK/source archives by
hash. Canonical current-functions.json.gz plus artifacts/cpupri_find/ export the
accepted next intake; unchanged residents keep their preceding canonical paths.
Own raw/build retirement follows the evidence/CSV push, retaining canonical
inputs and the small extracted evidence.

After `7697695e2` and its28 CSVs were pushed, RT removed only its completed
ABI-frontier build leaf and published preparation/guest/code trees: 8 paths,
10338 regular files, 648208384 unique allocated file bytes.
No live process referenced those paths. Deep raw citations above now identify
retired output; committed extracts retain observations. All1079 current359
artifact/image references and its manifest remain hash-identical. All6 retained
source/runtime/SDK dependency archives pass CRC; inputs.zip also retains the
actual JIT/native assembly/binary readback. Canonical359 triples, current image,
manifest and all input archives remain, with two reusable RT build roots.
[Removal inventory](../../archive/experiments/rt-live/abi-frontier-data/retirement.csv).
