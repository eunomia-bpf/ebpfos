# Preserve selector close-on-exec across successful updates

The shared process-view updater now preserves the selected descriptor's flags
when publishing a candidate. Separate native/compiled KVM pairs reproduce
**four unwanted selector inheritances per pre-fix guest and zero after repair**.
Each guest also passes four deliberately inheritable selections. Both methods
of existing and newly constructed objects retain their expected versions.

The source-function headline remains **362 linked together:259 scheduler and
103 elsewhere;134/1,012 canonical BusyBox members**. This is RT's PP follow-up
using the retained **272-function/230-scheduler** replay, not a new source-function
admission or execution measurement of the current362 cohort. No timing study ran.

## Failure and repair

`rt_function_view_update_prepared` saved the selected slot's flags and restored
them on callback refusal, but installed successful candidates with `dup2`.
That operation clears `FD_CLOEXEC` on its destination. An explicit close-on-exec
policy therefore disappeared before the update callback ran, and a later exec
inherited the process view. Checking only failed updates missed this path.

Candidate publication now uses `dup3` with the original `O_CLOEXEC` setting,
just as restoration already does. The descriptor and its flags are installed
in one syscall before calling `apply`; a separate post-publication `fcntl`
would leave a changed policy visible to that callback. Preparation, ownership,
serialization, error recovery and ordinary bound method calls are unchanged.
This is one generic cold-path repair built by RT without waiting for another lane.

Process entry intentionally makes the initial selected view inheritable, as
specified by `function_view_process.h`. Later application changes to that
slot's descriptor flags are now retained by in-process updates. This distinction
does not change process entry, create automatic syscall interception or authorize
fork/exec during an update or pending recovery.

## Real KVM comparison

Raw: `results/rt-pp-success-flags-20261017-01/{before,after}/{native,compiled}/`.
Four separate four-vCPU/2GiB guests run the identical corrected worker. Two
unprivileged BusyBox process groups exercise both view versions, before and
after the ordinary version change, with both descriptor flag values. Each
successful update constructs a real factory object while the candidate is
selected. After the update returns, an actual fork/exec of the static worker
checks whether slot127 survived. The probe opens no replacement descriptor
before its `F_GETFD`. Old objects and new objects then execute split and remap
operations against shared and private file mappings, checking data and holes.
A second successful update restores the initial view; a real constructor checks
its version, and descriptor counts return to their initial values.

| Per guest | Before native | Before compiled | Fixed native | Fixed compiled |
|---|---:|---:|---:|---:|
| Candidate / restoring updates | 8 / 8 | 8 / 8 | 8 / 8 | 8 / 8 |
| Actual exec probes | 8 | 8 | 8 | 8 |
| Callback flag mismatches | 4 | 4 | 0 | 0 |
| Unwanted selector inheritances | 4 | 4 | 0 | 0 |
| Correct inheritable / close-on-exec cases | 4 / 0 | 4 / 0 | 4 / 4 | 4 / 4 |
| Successful recovery after real restore refusal | 8 | 8 | 8 | 8 |
| Checked split / remap requests | 208 / 176 | 208 / 176 | 208 / 176 | 208 / 176 |

[Update flags/exec](../../archive/experiments/pp-process-versions/success-flags-data/updates.csv),
[object bindings](../../archive/experiments/pp-process-versions/success-flags-data/objects.csv) and
[64 new method results per guest](../../archive/experiments/pp-process-versions/success-flags-data/methods.csv) retain every
case. The expected method return and sampled file state match the separately
booted native oracle. This compares the admitted split/remap policies on supplied
objects; it is not a differential of every linked scheduler function.

The previous128/96 split/remap concurrency subset is extracted independently
in [before](../../archive/experiments/pp-process-versions/success-flags-data/before-regression/outcomes.csv) and
[after](../../archive/experiments/pp-process-versions/success-flags-data/after-regression/outcomes.csv). It includes eight
constructors contending during real incomplete two-export refusal. Another48/48
requests exercise existing objects while failed selector restoration is pending
and existing/fresh objects after recovery; [recovery ledger](../../archive/experiments/pp-process-versions/success-flags-data/recovery.csv)
and [actual methods](../../archive/experiments/pp-process-versions/success-flags-data/recovery-methods.csv) preserve those cases.
All eight real `RLIMIT_NOFILE`/`dup3` failures per guest still retain the backup,
block acquisition with `EOWNERDEAD`, fail a retry without losing the backup, and
recover after the caller repairs the limit. Sixteen idempotent recovery checks
per guest remain. The new successful-update cases add32/32 requests.

Both compiled guests admit, link and restore all272 retained source entries,
including230 scheduler entries, with2062 entry-byte checks and zero load,
cold-link or runtime errors. All complete BusyBox bodies match native;
complete block counts are before native 2; before compiled 38; after native 2; after compiled 38. Partial blocks have no equivalence credit.
[Runtime before](../../archive/experiments/pp-process-versions/success-flags-data/before-regression/shared-runtime.csv),
[runtime after](../../archive/experiments/pp-process-versions/success-flags-data/after-regression/shared-runtime.csv).
Binding and workload evidence do not establish an individual hit/state differential
for each linked source function. Final child VMA release still makes the two
policy program IDs disappear; physical JIT memory reclamation is not inferred.

## Controlled code, diagnostics and limits

Both native and compiled pairs boot the identical Linux7.1.8 build6 bzImage,
SHA256 `63d2859bebaa14c5c4ecc245afd57348359098d7a7234d57e7c2ff4cd97a0314`. LLVM/Clang18.1.3 emits the BPF policies; GCC13.3.0 builds the
static worker. Existing L1/verifier extensions and the inherited2,048-subprogram
ceiling (upstream256) remain explicit. No kernel, verifier, JIT, budget,
KOperation, interpreter or code cache changes are made. The allow/restrict
policies retain three checked functions each,12/32 processed instructions.
No whole-image compile batch ran. [Tools](../../archive/experiments/pp-process-versions/success-flags-data/tools.csv),
[images](../../archive/experiments/pp-process-versions/success-flags-data/images.csv), [inputs](../../archive/experiments/pp-process-versions/success-flags-data/inputs.csv).

Both bound-export `.text` sections and both `raw_tp/sys_enter` load-root sections
are byte-identical before/after. Thus this change adds no version-selection
instruction to those ordinary method bodies. This is an ELF-byte comparison,
not a JIT comparison, measured per-call cost or speedup. New timing samples:zero.
All five existing C/C++ owner clients compile. The owner remains64 bytes with
selected at offset40; no live layout migration ran.
[Policy bytes](../../archive/experiments/pp-process-versions/success-flags-data/policy-code.csv),
[client builds](../../archive/experiments/pp-process-versions/success-flags-data/client-compatibility.csv),
[owner layout](../../archive/experiments/pp-process-versions/success-flags-data/owner-layout.csv).

The first two native diagnostic boots stopped because the test used a factory
object fdinfo reader on a function-view descriptor. That reader requires a
`policy_remap_program` field which a function view does not expose. Both stopped
at worker line61 with controller result1, before completed inheritance cases.
The corrected worker constructs a real object through the restored selection
before reading its factory metadata. Both failed guests and their initial
worker source/binaries remain in the input archive; neither is counted as
passing execution or a product regression. [Diagnostic extract](../../archive/experiments/pp-process-versions/success-flags-data/diagnostics.csv).

Exact frozen before/after source closures, actual workers/managers/policies,
commands, section bytes and diagnostic records are retained in
`results/rt-pp-success-flags-20261017-01/source-inputs.zip`. It references the
unchanged104,339,938-byte historical image/SDK/component bundle
`results/rt-pp-waiter-20261017-01/replay-inputs.tar.gz` by path/hash rather than
duplicating it. Header builds use the pinned kernel checkout; that header
revision is not asserted to identify this historical image's source commit.
The standalone `success_flags_report.py` extracts this run without historical
raw output. Raw/build deletion follows this analysis/CSV push, retaining both
archives and the current362 canonical artifacts. Native diagnostic factory and
reference helpers, supplied lifetime contracts, task-entry routing, arbitrary
external-effect undo and live-object migration remain open.

After `f7498ad02` and its31 CSVs were pushed, RT removed only
its completed pp-success-flags build leaf, both corrected guest pairs, initial
diagnostic guests and extracted raw packages: 16 paths,
11701 regular files, 1423142912 unique allocated file bytes.
No live process referenced those paths. Deep raw citations above now identify
retired output; committed extracts retain the observations. All1088 current362
artifact/image references and its manifest, the retained PP replay bundle and
source-input archive stayed hash-identical. The archive passes CRC and the replay
bundle passes gzip integrity. Two reusable RT build roots remain.
[Removal inventory](../../archive/experiments/pp-process-versions/success-flags-data/retirement.csv).
