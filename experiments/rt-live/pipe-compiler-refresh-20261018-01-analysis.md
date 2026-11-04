# Refresh the pipe/allocation compiler and collect complete object imports

Raw: `results/rt-pipe-compiler-refresh-20261018-01/`.

The same65 unique source names (46 pipe definitions plus23 allocation-related
roots) now use a complete committed compiler/header snapshot7637663b8, Clang/LLVM
18.1.3. Every lowering pass, code generator and source frontend is rebuilt from
that snapshot; runtime entry-preparation binaries, configured Linux source,
45-declaration image and native verifier stay unchanged. The preceding source
comparison used3ec4cbcff plus0acf73a4a and87c8ccea6; this is a multi-rule refresh,
not an isolated causal test of one compiler patch. Kernel remains ed435a749;
no kernel change, new KOperation or verifier/budget change.
[Identities](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/identities.csv),
[actual compiler binaries](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/compiler-tools.csv).

Two scoped KVM admission guests preserve every previous result: pipe25 compiled,
8 complete-object admissions and6 prepared entries; allocation-related18 compiled,
4 complete-object admissions and1 prepared entry. No compile/admission loss and
no gain. The12 storage-identity and8 indirect-target refusals remain on this
image. This is not the whole-image census or a complete allocation-path replay.
[Every root](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/source-comparison.csv),
[counts](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/source-counts.csv).

A separate native/compiled KVM pair uses the common named pipeline with ordinary
BusyBox FIFO traffic on CPU1. Five helpers link together5→0→5→0,25 entry-byte
checks pass and all native prefixes restore. Six foreground windows match
native;269 native and2,430 compiled FIFO payload checks pass across all command
phases. Actual compiled pipe_unlock calls total1,492,including1,420 on CPU1.
Other four entries are unobserved. Per-entry journals/quiescence remain; this
is not one atomic component transaction, individual state/effect equivalence,
layout migration or deliberately held old frames. Counters add work, so
per-call median/tail remain unmeasured.
[Readback](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/live/readback.csv),
[CPU counts](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/call-counts-cpu.csv),
[payload checks](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/background-checks.csv).

This adds0 names. The checked read-only coverage snapshot is3,572 linked/274
witnessed (four names above the preceding RT3,568 snapshot are concurrent work,
not RT credit);scheduler299/74,VFS206/29,BusyBox173/147. Largest refusal groups
remain20 missing imports,12 unbound storage identities and8 indirect target sets.
[All65 outcomes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/outcomes.csv),
[classes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/refusal-classes.csv),
[headline](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/headline.csv),
[bounded guest throughput](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/baseline/throughput.csv).

## One image request sees imports after the first failed extern

The shared `image` command accepts repeatable --import-objects source-result
receipts alongside --import-refusals. It reads actual compiled ELF undefined
symbols with llvm-nm and considers only existing catalogued function declarations.
The old first-error-only selector sees5 usable additions; complete object
inspection finds26 usable outside imports. Full declaration metadata/context
flags and current-image provider checks remain. An unreadable compiled object
fails preparation rather than silently reporting no imports. Nothing here
admits or authorizes a call: every resulting graph still needs actual-image
prototype matching, verification and entry/context checks.
[Command](../rt-component-runtime/README.md),
[complete selection/refusals](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/import-plan.csv),
[selected71-declaration input](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/native-set71.def).

The scan also finds alloc_pipe_info,free_pipe_info,put_pipe_info and the absent
round_pipe_size_ul inside the requested pipe component. Its source membership
makes them component_body_required,not new native forwards. Seven imports have
no checked declaration and three require unavailable native adapters. The
71-declaration image build was in progress at first checkpoint1e2a325cb;26
selections received no admission/link credit there. The completed replay follows.

All39 related host methods pass,including a real two-import ELF whose later
import is invisible in the first load error,metadata retention,component-member
refusal and an unreadable-object error. Initial host-test collection hit an
indentation NameError;the corrected tests pass and the preparation diagnostic
is retained separately. These are host controls,not KVM execution.
[Controls](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/host-controls.csv).

Disk: old pushed pipe/import source/runtime scratch and both previous raw
runtime pairs are retired after9c3d96c90;current inputs remain in two RT build
roots. The exact removed file/logical-byte totals are in the
[retirement extract](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/retirement.csv).
Neither complete functional unit nor the broad mutable-state PoC6 is accepted.

## Completed71-declaration image: the later barriers remain

The shared image request succeeds in268.800s,reusing953 completed configured
native-object logs and the same pinned native helper tree;new image and BTF
are measured inputs to both fresh scoped source runs. Two admission KVM guests
and a separate native/compiled runtime pair execute. All prior complete
admissions retain. Pipe remains25 compiled/8 complete-admit/6 prepared;
allocation-related compilation falls18→16 while complete admission remains4
and preparation1. __alloc_pages_slowpath and warn_alloc now stop earlier at
real warn_alloc/_printk source-versus-image ABI checks. bad_page,already not
compiled before,also reaches that boundary check. No rejection is waived and
the18→16 compile decrease is reported,not credited as progress or as fixed
storage identities.
[Every paired source result](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/source-comparison.csv),
[counts](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/source-counts.csv),
[actual image/BTF hashes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/identities.csv).

The common named service again links5 together→0→5→0 with25 matching entry-byte
checks and all original prefixes restored. All302 native and2,436 compiled
FIFO payload checks pass;the compiled workload spans phases0…4,and6 foreground
windows match native. Compiled pipe_unlock runs1,476 times,including1,404 on
CPU1;per-PID totals agree. Only that entry is observed here. **New links0**,
checked union**3,572/274**;this is the same union snapshot,not extra RT credit for
concurrent arrivals. The guest pair takes21.8596s,823 repeated activations/hour
and0 new names/hour;that interval excludes compilation/image building.
Per-call median/tail and individual state/effect equivalence remain unmeasured.
[Checked bindings](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/live/readback.csv),
[CPU counts](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/call-counts-cpu.csv),
[PID counts](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/call-counts-pid.csv),
[payload checks](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/background-checks.csv),
[throughput](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/throughput.csv).

Every65-name outcome remains reported:5 links/60 refusals. Missing-import
stops20→17,storage stops12→11,indirect targets8 unchanged. The lower storage
count is an earlier ABI stop masking warn_alloc's old storage failure,not a
storage repair. Other stops are5 pointer-provenance,5 entry emission,3 native
ABI,2 codegen,2 prototype,2 assembly,one ownership,one ordinary program context,
one cold entry context,one field-store metadata andone other.
[All classes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/refusal-classes.csv),
[all detailed outcomes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/outcomes.csv),
[changed causes](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/cause-changes.csv).

The real pipe_fasync path now passes its earlier missing fasync_helper import
and reaches instruction35: file.private_data produces rdonly_untrusted_mem(sz=0),
which cannot satisfy mutex_lock's object argument. A native pointer cast does
not establish that this allocation is pipe_inode_info or provide its writable
mutex authority. pipe_ioctl has the same observed prototype barrier. Pipe
construction also needs original lock-class keys/string identities;substituting
byte-equal allocations can change escaped identities. Eight callback/indirect
target closures remain. Existing pipe_lock actual program-context and
allocation gfp_pfmemalloc_allowed cold-context refusals retain. No helper-set
relaxation,pointer trust assertion,callee stub or internal native forwarding is
introduced. The full pipe path and full allocation path remain unaccepted.

Object selection is landed in1e2a325cb;the actual image71 replay does not move
the headline. The next functional repair must establish the constructor's real
object/field/callback contracts rather than another first-extern image rebuild.
The already-passed immutable shared group_info case remains bounded;this step
adds no mutable shared-state,worker/IRQ,descriptor-transfer or joint effect
rollback acceptance. The initial evidence-extraction script missed its Python
module path;setting PYTHONPATH repairs extraction without altering KVM outputs.

Disk: retired superseded pushed baseline source/runtime scratch,baseline raw
pair and45-declaration image after1e2a325cb;the active71 image and source/runtime
inputs remain. Also removed16,062 unused duplicate historical CSV/Markdown
reports from the new compiler snapshot,retaining every program source/header.
These are logical file bytes,not a claimed physical filesystem saving.
[Baseline retirement](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/imports71/retirement.csv),
[snapshot retirement](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/snapshot-prune.csv).


Publication:framework1e2a325cb,actual image71 KVM e9685e23a are pushed.
Afterwards,the six largest inactive old RT image/source raw subtrees are
retired;active source lists,catalog,71-image inputs and its runtime/refusal
logs remain. The common compact reader still validates both5-entry/25-check
cohorts after retirement. This host readback is not additional KVM execution.
[Raw retirement](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/raw-retirement.csv),
[post-retirement readback](../../archive/experiments/rt-live/pipe-compiler-refresh-20261018-01-data/post-retirement-readback.csv).
