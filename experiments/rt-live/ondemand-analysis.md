# On-demand scheduler linking, October 16

**Functions linked in place: kernel/sched135; other image modules not rerun.**
Each function comes from its own independently loaded object. The controller
links all135 ready functions at one switch point, updates both versions and
restores every native entry under BusyBox. No complete-module admission is
required. The count matches the historical partial set; four names enter and
four leave on this preparation route. This is a linking count, not evidence
that every bound function was exercised.

Raw: `results/rt-ondemand-20261016-01/`.
[Module counts](../../archive/experiments/rt-live/ondemand-data/modules.csv), [all234 source outcomes and per-function
cost cells](ondemand-data/functions.csv), [guest outcomes](../../archive/experiments/rt-live/ondemand-data/arms.csv),
[complete journals](../../archive/experiments/rt-live/ondemand-data/journals.csv) and [three real load failures](../../archive/experiments/rt-live/ondemand-data/unresolved-loads.csv)
are extracted by `ondemand_review.py --run RAW --out EXTRACTS`.

The operator superseded whole-module gating with on-demand linking. The seven
remaining full-source storage obligations stay recorded in the
[preceding compiler analysis](direct-storage-analysis.md); they do not prevent
independent functions from advancing. No unverified function is activated.

The existing L1 direct linker accepted many entries but required all of them
to come from one program pair. `bpf_ebpfos_function_entries_open_many` now
accepts a program pair for each symbol. The same cold native prototype,
complete storage layout, independently verified global and native-call-context
checks apply. The journal owns every program reference, including maps and
callees. Unpublished failures free their references. Published graphs stay
resident because stopped CPUs do not prove suspended frames have returned.
Physical retirement remains open.

Each ready wave builds a pair of version hashes and one journal. Linux performs
its existing synchronized text-poke batch; the following stop-machine point
confirms publication before the switch completes. Text poking is not performed
with all CPUs stopped, since its own cross-CPU synchronization must run. This
is not a proof that no old frame exists or that every instruction changes at
the same instant. Unchanged Linux state layouts and retained old graphs permit
in-flight frames. Failed preparation publishes nothing; workload failure
restores the wave's native bindings.

No program invocation gate executes on a source call. The existing native
entry's five-byte patch site becomes one direct `jmp` to its verified native
JIT function. Binding, version checks, locks, descriptor lookup and accounting
run only in the cold manager. All135 installed targets match the actual JIT
addresses in both versions (270 checks); all135 original16-byte prefixes match
after restoration. JIT dumps are retained per function and version. This
establishes the binding shape, not equal-to-native whole-body speed: normal
JIT prologues, spills and compiled boundary calls remain compiler work.

**Per-call nanosecond costs are unmeasured in this round.** The operator stopped
new timing studies, so median/tail cells remain empty. The binding contributes
one direct jump per call and no framework lock, atomic, ticket, counter or
lookup. Earlier timing observations used other compiled graphs and are not
relabelled as costs of these independent objects. No zero-overhead or
few-nanosecond whole-function claim is made.

`ondemand_prepare.py` consumes retained WK artifacts without function-specific
code or configuration. Each original is prepared independently with the normal
image linker, checked native-boundary importer, real kernel storage and source
write metadata. Other registered functions remain ordinary checked native
calls, whose existing entries can themselves be linked later. Root names,
objects, caller ABI requirements and field tables are generated from the
source/BTF, not hand-written adapters. The emitter now publishes an atomic
ready snapshot after each completed unit, allowing a consumer to proceed
while unrelated preparation continues. Two final collector controls reproduce the preceding executable sections and
field tables exactly ([CSV](../../archive/experiments/rt-live/ondemand-data/stream-controls.csv)).
The diagnostic controller validates
one ready snapshot and restores bindings after its workload; a permanent
runtime watch loop is not claimed by this experiment.

Of234 retained scheduler source artifacts,138 independently emit and135 load
in non-sleepable replacement context and pass cold link preparation. The
other96 retain their compiler/entry-site outcomes. The original preparation
collector records28 empty-entry cases as `StopIteration` with an empty reason;
the final CLI reports that condition explicitly. The extract preserves that
distinction. The initial full native list also exposes duplicate source
mappings unrelated to the selected leaf; the final producer imports only its
actual undefined symbols and their declared native aliases/contracts. It does
not choose between ambiguous mappings that the leaf actually needs. The
actual initial failure and completed per-unit commands remain raw.

`print_dl_stats` and `print_rt_stats` reject with nullable pointers passed to
trusted arguments of `print_dl_rq`/`print_rt_rq`. `set_next_task_idle` rejects
its pointer-containing `rq` argument to `__update_idle_core`. These are actual
verifier failures, not failed publication and not permission to remove checks.
U/P: their native contracts remain outstanding. These three stay native while
the other135 link. Every linked function has its own loaded program pair;
there is no combined scheduler BPF object in this wave.

Relative to the preceding135-entry set, `dl_bw_alloc`, `dl_bw_deactivate`,
`dl_bw_free` and `local_clock` enter; `account_process_tick`,
`account_system_time`, `init_dl_rq` and `place_entity` remain native on this
independent preparation. This is a route comparison, not an isolated compiler
causal claim or an increased total count.

Five actual four-CPU KVM guests cover a two-object first wave, separate native
Linux, the full compiled wave and a forced workload failure, plus the unchanged legacy single-object
preparation interface. That legacy control opens and closes a cold journal
without publication or source execution. Both successful
full arms complete identical BusyBox output, CPU3 offline/online, eight RR
workers and nine interval checks. All retain TSC; no timing samples are taken
and no kernel fault is reported. A malformed final export refuses after prior
candidates have been prepared, before any entry changes. The forced-failure
arm links135, kills its workload, restores every original prefix and closes
its journal. This checks binding rollback, not source-effect/state migration.
Per-function result/state differentials remain unmeasured.

The incremental native image uses the retained coherent Linux machine object
plus the updated cold linker object; all scheduler native bodies remain the
separate oracle. The old component ABI/root allocation diagnostic is unrelated:
its scalar word5 result store falls inside the fixed component frame's
read-only input region. The earlier checkpoint's description of an omitted
write-region declaration was incorrect; that frame permission is fixed, not
configurable. Its nine allocation reads still have zero execution credit.

Reproduce the scoped preparation with `ondemand_prepare.py --manifest WK_MANIFEST
--units WK_UNITS --source-btf SOURCE_IMAGE --image LINK_IMAGE --native-set
DECLARATIONS --source-authority WRITES --tools FROZEN_TOOLS --native-pass
NATIVE_IMPORT_PLUGIN --storage-pass STORAGE_PLUGIN --work WORK --out RAW`.
`entry_build.py --independent --sites functions.json` builds the common cold
manager/controller, deriving capacity from that manifest. Its executable
sections match the KVM-tested binaries byte for byte
([CLI controls](../../archive/experiments/rt-live/ondemand-data/cli-controls.csv)). The raw `sources/` directory retains the actual native build, controller build
and KVM transport commands. The complete234-unit preparation uses the recorded
pre-streaming collector; its emitted objects are the KVM inputs. No whole-image
eBPF batch, verifier change, raised budget or new KOperation is involved.

After publication, retire1,535,153,264 logical bytes of completed RT build
intermediates/guest staging and the two preceding storage raw roots, whose
analyses/extracts were already pushed ([retirement](../../archive/experiments/rt-live/ondemand-data/retirement.csv)).
Retain the current running-image inputs,138 emitted objects/IR/authority tables
(including three refusal cases for triage), current JIT/verifier output, the
shared SDK/source pool and P's borrowed `provider-native.bc`. Two owned build
roots remain. The three previously uncited historical raw archives are untouched.
