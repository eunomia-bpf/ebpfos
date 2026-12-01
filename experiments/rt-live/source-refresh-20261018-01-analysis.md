# Current-source pipeline repaired; no new linked names

Raw: `results/rt-source-refresh-20261018-01/`.

The final scoped61-name run compiles56, completes53 source admissions,
prepares45 entries and links44→0→44→0. All44 original slots restore,
220 decoded entry-byte records pass, and six workload windows match the
separate native arm byte for byte. **New linked names:0.** The frozen
baseline stays3,474; the current shared reader reports3,478 linked/269
witnessed,including four concurrent additions from other work. RT adds no
new witness. These are unions of scoped cohorts,not one jointly active image.
No whole-image eBPF batch runs.
[Headline](../../archive/experiments/rt-live/source-refresh-20261018-01-data/headline.csv),
[readback](../../archive/experiments/rt-live/source-refresh-20261018-01-data/live/readback.csv),
[current union](../../archive/experiments/rt-live/source-refresh-20261018-01-data/current-union.csv).

The five preceding task_struct layout stops use176-member source descriptions
against178-member current headers. Unmodified C is refreshed for disable_TSC,
kthread_unuse_mm,unwind_deferred_request,tracing_record_cmdline and
set_power_ctl_ee_state inside the same61-name cut. Exact layout matching stays
unchanged. The new generic --source-tree option rebases source includes,forced
headers and prefix maps while preserving generated configuration headers.
A real Clang control distinguishes stale constant103 from refreshed142;
default replay and sibling roots stay intact.
[Source outcomes](../../archive/experiments/rt-live/source-refresh-20261018-01-data/source-outcomes.csv),
[header controls](../../archive/experiments/rt-live/source-refresh-20261018-01-data/host-controls.csv).

Clang otherwise omits extern object declaration debug types. A companion
frontend pass now retains their actual C types,qualifiers,BTF declaration tags
and assembler linkage names. The LLVM source pass removes its temporary
records before lowering. It allocates no object and grants no field,lifetime
or native-call permission. Defined objects keep their own metadata,including
extern names that alias another same-TU definition. Unknown annotations remain
unsupported. Three O0/O2/Os controls retain identical native instructions and
relocations;40 existing source-retention controls pass.
[Declaration controls](../../archive/experiments/rt-live/source-refresh-20261018-01-data/declaration-host-controls.csv).

Two observed shared-pipeline bugs are repaired. An explicit native set now
reaches the early native-boundary stage before checked pointer uses,so the
required NULL guard precedes trace_save_cmdline. Nullable input remains
nullable. Catalog-free compilation also uses the census path's per-root
boundary context and graph readback:the measured root cannot disappear into
a native import. Other declaration lines remain verbatim,and the existing
C++ importer checks every actual prototype. Thirteen shared/tree controls pass.
Real LLVM controls reproduce msr_set_bit body removal without protection and
retain it with protection. The final KVM run restores both affected scalar
roots. These fixes are landed in149ac5d67 and6e42c0680.
[Root controls](../../archive/experiments/rt-live/source-refresh-20261018-01-data/root-protection.csv).

The next source verifier stop exposed a native-image recipe bug. The image
contained both178- and176-member task_struct records. None of96 unreplaced
archive objects retained that debug type; Linux's separately linked
init/version-timestamp.o did. The shared image builder now refreshes this
actual link input by its saved header dependencies and selects it outside the
archive. Committed revision replay avoids changing the shared kernel checkout.
Four host recipe controls,including real Clang layout replay,pass. The pinned
ab1a7a3dd image builds953 configured objects and28 link/package stages with
zero failures,and now has exactly one178-member task_struct. The image keeps
the same31 declared native registrations. This is an incremental native Linux
image rebuild,not a whole-image eBPF compilation/admission run. The recipe fix
is landed in27e700567.
[Build](../../archive/experiments/rt-live/source-refresh-20261018-01-data/image-build.csv),
[types](../../archive/experiments/rt-live/source-refresh-20261018-01-data/image-types.csv),
[controls](../../archive/experiments/rt-live/source-refresh-20261018-01-data/link-object-controls.csv),
[inputs](../../archive/experiments/rt-live/source-refresh-20261018-01-data/inputs.csv).

tracing_record_cmdline now completes independent global-body verification
(25 processed instructions,two global functions). Its native machine code
has ENDBR followed directly by a GS load,with no reserved/ftrace entry slot.
Entry preparation correctly refuses it. This is one new source admission and
zero new links. The five former layout stops are now three current-task
initializer obligations,one unavailable mutex_lock binding and this independent
patch-site refusal. The final17 refusals are:

| Class | Functions |
|---|---:|
| Missing entry patch site |8|
| Current-task initializer evidence |3|
| Missing image binding |2|
| Missing native mutex_lock |1|
| Pointer-store field authority |1|
| Per-CPU pointer bounds |1|
| Cold entry_check(-91),no finer acknowledged diagnostic |1|

[Normalized classes](../../archive/experiments/rt-live/source-refresh-20261018-01-data/normalized-refusals.csv),
[all61 outcomes](../../archive/experiments/rt-live/source-refresh-20261018-01-data/outcomes.csv).
The91 historical pointer-result refusals still require unsupported return
contracts;no pointer is hidden in an integer. Stronger callback payload and
lifetime contracts stay checked. Missing native entries/caller connections
remain separate;this run establishes no new caller coverage or own-entry
credit for those bodies. The largest remaining scoped class is missing patch
space;the layout experiment has not moved the linked headline and is closed
at this result rather than counted as a completed coverage gain.

Earlier diagnostics remain explicit. The historical broad native catalog
first selected boundaries outside the actual31-entry image;the explicit-set
attempt then exposed missing extern declarations and same-TU assembler aliases.
Three five-root source-admission guests respectively stop on unresolved imports,
a nullable native argument,and ambiguous kernel types. A larger integration
attempt omitted retained bitcode's --source-btf relocation argument and used
stale instruction IDs;its one admission receives no link credit. Correcting the
argument gives51 admissions/42 settled links before root protection restores
53/44. All208 source outcomes are retained as compact data. There are six
source-admission boots and four native/replacement boots,ten total;the final
result uses one source boot plus a separate runtime pair.
[Attempts](../../archive/experiments/rt-live/source-refresh-20261018-01-data/diagnostic-attempts.csv),
[boots](../../archive/experiments/rt-live/source-refresh-20261018-01-data/boot-counts.csv).

The final command uses tools/rt.py source --through run,which delegates to the
common tools/rt.py batch --interface named service. Both runtime guests have
4GiB/four CPUs and use the same BusyBox/file/process workload plus CPU3
hotplug. Native is a separate boot of the L1-enabled native Linux image with
the original bindings,not a newly built stock kernel. Removable count-only
sampling sees16 existing entries:four calls across two already witnessed
functions,and fourteen sampled functions with zero calls. Twenty-eight linked
functions are unsampled. Per-function equivalence and per-call median/tail
cost remain unmeasured;the bounded workload comparison is not a proof of every
function's state effects. Actual compiler binaries/plugins are recorded;the
retained componentizer BPF codegen driver rejects --version,and is identified
by its actual binary hash instead. Kernel verifier/JIT code,budgets and all
prototype/layout/field guards remain unchanged in this step.
[Commands](../../archive/experiments/rt-live/source-refresh-20261018-01-data/live/named-commands.csv),
[workload](../../archive/experiments/rt-live/source-refresh-20261018-01-data/live/named-workload.csv),
[positive counts](../../archive/experiments/rt-live/source-refresh-20261018-01-data/positive-cpu-counts.csv),
[compiler identities](../../archive/experiments/rt-live/source-refresh-20261018-01-data/compiler-identities.csv).

The final source command takes197.572s,including preparation and its three
boots;its runtime guest pair takes33.924s. New linked/hour is0 in both scopes.
Repeated44-link revalidation rates are not headline growth or sustained workstream
throughput. Earlier image rebuilding and diagnosis are outside those intervals.
[Guest interval](../../archive/experiments/rt-live/source-refresh-20261018-01-data/throughput.csv),
[command interval](../../archive/experiments/rt-live/source-refresh-20261018-01-data/integration-throughput.csv).
Existing per-function quiescence and code-binding rollback journals are used.
There is no atomic44-entry switch,forced-failure guest,application-effect
rollback,layout migration or new per-process compatibility/usefulness result.
PoCs5/6 remain unaccepted with their timeboxes closed. Only the next image's
five compact inputs are retained for follow-on scoped work.
[Next inputs](../../archive/experiments/rt-live/source-refresh-20261018-01-data/retained-inputs.csv).

Execution evidence is pushed in81259a4e4. Post-publication compact readback
passes all44 bindings/restorations and220 entry-byte records. After that push,
retired both completed RT build trees and this raw tree:34,595 files and
1,029,534,211 logical bytes. Allocated path totals are recorded separately;
this is not a net-freed-disk measurement. No active process argument named a
retired input,own RT build roots are now0,and five next-image inputs remain
canonical. Compact readback still passes after retirement. No execution is
claimed after deleting the raw outputs.
[Post-publication checks](../../archive/experiments/rt-live/source-refresh-20261018-01-data/post-publication-readback.csv),
[retirement](../../archive/experiments/rt-live/source-refresh-20261018-01-data/retirement.csv),
[retirement checks](../../archive/experiments/rt-live/source-refresh-20261018-01-data/retirement-readback.csv).
