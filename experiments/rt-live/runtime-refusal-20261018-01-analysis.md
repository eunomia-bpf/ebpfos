# Existing instruction contexts now link26 functions together

Raw: `results/rt-runtime-refusal-20261018-01/`.

The shared named pipeline now links26 additional functions at their actual
native entries,then unlinks and rolls back26→0→26→0. The frozen whole-image
source union grows3,420→3,446. This is a union of scoped KVM cohorts,not3,446
simultaneously resident functions. The new simultaneous cohort is26. There
are130 actual entry-byte checks and exact native-byte restoration. Five
replacement-guest workload windows match a separate native boot byte for byte.
The removable observer samples16 prepared names;11 successfully attached linked
functions record zero calls. The other15 linked functions are unobserved.
Consequently this run adds26 linked names and no witnessed names;the witnessed
union stays261. Per-call costs and per-function equivalence are unmeasured.
[Functions](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/live/functions.csv),
[commands](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/live/named-commands.csv),
[workloads](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/live/named-workload.csv),
[entry bytes](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/live/entry-bytes.csv),
[headline](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/headline.csv).

The historical missing-native-registration runtime class supplies60 original
source bodies. Initial retargeting against the larger current native catalog
produces59 compilations,58 complete source admissions and49 prepared entries.
All49 replacement loads fail before activation with a KOperation registration
error. Resolving their actual BTF IDs refines that error into28 MSR operations,
15 per-CPU operations and six other core instructions. This supersedes the
initial overly broad diagnosis of one shared syscall-only filter:the per-CPU
families already permit raw tracepoints,but reject replacement tracing loads;
some core instructions are registered only for syscall programs. The exact
first error remains in every raw diagnostic extract.
[Initial preparation](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/preparation.csv),
[resolved instruction names](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/instruction-refusal-names.csv),
[initial outcomes](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/runtime-outcomes.csv).

The initial native/replacement pair activates zero entries. Its generated
rollback requests return `no_transaction`;the shared protocol check correctly
fails. Native fallback output earns no execution or throughput credit.
[Failed-run commands](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/commands.csv).

Kernel `67bd856e7`,parent `d7e635e16`,extends the common syscall registration
filter only for existing instruction descriptors and their actual proof-service
IDs. The new domain is a non-sleepable component TRACING/BPF_TRACE_REPLACE load.
Unrelated services keep their syscall-only policy;other tracing attachments,
non-component programs,sleepable programs and missing metadata remain refused.
The ordinary verifier,proof expansion and cold native-entry closure checks still
run. No new KOperation,verifier analysis,budget,interpreter,JIT,code cache or
ordinary-call instruction is introduced. Fifteen host controls exercise the
actual filter;configured wrmsr,rdmsr andpercpu_arithmetic compilation passes.
[Controls](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/context-controls.csv),
[builds](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/kernel-builds.csv).

The common `tools/rt.py image` command builds the updated substrate with31
existing native declarations selected from this cut's imports,retaining their
original contracts and context flags. All31 actual linked-ELF registration pairs
resolve;the boot reports `registration=0 replacement=0`. The new image differs
from the initial full-catalog image in native catalog and task layout as well
as instruction registration. These runs are not a matched compiler-admission
delta. Every original body is retargeted,compiled and admitted again against the
new image;no old image's receipt or local instruction ID authorizes linking.
[Actual native registry](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/native-registry.csv),
[identities](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/identities.csv).

Offer all60 original names plus is_endbr from the scalar-span step. Of61 names,
54 compile,52 pass complete source admission and45 prepare. All45 emitted
entries enter one shared `tools/rt.py batch --interface named --guest-jobs 2`
request. Twenty-six link;35 total names retain refusals. The remaining classes
are18 instruction registrations,seven missing native patch sites,five task_struct
layout mismatches,two missing image storage/bindings,one pointer-store authority
refusal,one per-CPU pointer-bounds refusal and one live cold-entry check(-91).
The live entry check has no finer acknowledged diagnostic;its successful verifier
log does not explain that later refusal. No safety check is removed to admit
any of these names. [Every outcome](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/outcomes.csv),
[classes](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/refusal-classes.csv).

The18 remaining instruction errors resolve to11 per-CPU store/CMPXCHG callers,
six core-instruction callers and one faulting-load caller(is_endbr). These are
real residual program-context restrictions,not missing native functions or
unverified successes. The largest next subset is the11 per-CPU callers.
[Resolved residuals](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/instruction-refusal-names.csv).
The91 historical pointer-result runtime refusals remain a separate unsupported
replacement ABI;no pointer is hidden in a scalar return.

The repaired native/replacement pair takes24.834s,about3,769 new links/hour
within guest staging,boot,execution and export only. More usefully,the measured
updated-image-build-through-checked-readback interval is1,016.746s(16.95min),
about92.1 new links/hour. The latter uses the image driver's actual process-start
CLOCK_BOOTTIME ticks and the readback completion clock;it includes image build,
source compilation/admission,preparation and both guests. It excludes prior
failure diagnosis and implementation work and is not a sustained workstream rate.
All candidate loads and cold checks remain;only the whole-workload differential
is shared at each switch point. No serial per-function differential or new timing
study is added. [Guest scope](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/throughput.csv),
[integration scope](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/integration-throughput.csv).

This is unchanged-layout global code binding and rollback. It establishes no
state/effect rollback,new per-process compatibility,two different compatible
algorithms or usefulness win. PoCs5/6 remain unaccepted with their timeboxes
closed. Missing native entries and static linked-caller connections remain
[separate](../../archive/experiments/rt-live/entry-contract-20261018-01-data/missing-entry-summary.csv) from own-entry
and witnessed counts.

A final shared-reader refresh initially stopped on an incomplete workstream's
x86_default_set_root_pointer claim. The generic reporting repair withholds such
names,retains each table's pending/refusal detail,and continues aggregating
unrelated checked cohorts. It does not add the unreceipted name to evidence.
One regression injects a bare linked flag for a refused trace callback and
checks that the name stays out of the ledger while complete cohorts refresh;
the existing missing-source-analysis regression also passes. RT implemented
this small shared reporting fix directly instead of waiting for another workstream.
The refreshed reader confirms3,446 linked/261 witnessed,scheduler299,VFS198 and
BusyBox166. [Current union](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/current-union.csv),
[pending claims](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/pending-workstream-claims.csv),
[reader controls](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/reader-controls.csv).
The historical gap join now leaves670 entry checks(argument-zero217),337
missing native entries,and240 runtime refusals. Later checked names supersede
their original refusals;the original1,735-offer outcomes remain unchanged.
[Historical class join](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/historical-gap-current-classes.csv),
[remaining reasons](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/historical-gap-current-reasons.csv).

After KVM evidence commit `b10df4e47` was pushed,retirement removed24,196 owned
files and1,218,322,432 summed allocated path bytes(not net freed). Both current
RT build roots and raw runs are retired,as are three older inactive execution
image roots. No RT build tree remains. A check of active process arguments
found no remaining RT input references at retirement;an earlier check had
retained another workstream's inline-definition input until that work naturally
finished during this workstream's publication. No other workstream's build or source was
removed. Keep82,273,261 bytes in69 files under
`/workspaces/canonical/rt-runtime-refusal-20261018-01/`:the executable/BTF image,
31-entry native definition,small compiler metadata and61 original source units
for the next scoped repair. There is no raw replay archive. Compact receipt
readback after retirement still validates26 entries,130 byte checks and exact
rollback. The common union reader now reports3,447/261:concurrent U commit
`52ee14519` contributes one additional accepted name after this workstream's3,446
batch readback. RT's two repairs contribute28 links and one witnessed name;the
concurrent addition is not credited to RT. These post-retirement checks are
host readback,not new execution.
[Retirement](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/retirement.csv),
[retained inputs](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/retained-inputs.csv),
[active references](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/active-inputs-retained.csv),
[receipt check](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/post-retirement.csv),
[union check](../../archive/experiments/rt-live/runtime-refusal-20261018-01-data/fixed/post-retirement-union.csv).
