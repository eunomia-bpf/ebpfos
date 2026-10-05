# BusyBox end-to-end measurement

[STATUS.md](STATUS.md) has one headline: functions running through the unified
pipeline. Every canonical function is built once with its real entry generated
from the runtime image's BTF signature, imports and links. That object is
checked and installed; all accepted entries are substituted together in one
four-vCPU KVM BusyBox run and compared with the native output.

The [kernel/toolchain split](../../docs/design.md#kernel-versus-toolchain)
applies: LLVM C++ passes produce code and libbpf's C API reads BTF. Python
here consumes outcome tables and execution logs for reporting. It does not
generate or rewrite source, IR or BPF objects. L1 direct entries are the
runtime path; ftrace redirection remains a diagnostic.

## Refreshing retained native inputs

`measure-pin.py` captures the compiler table, cut inventory and source cohort
before booting, then retains those copies with the result. It traces the new
native image and reloads unchanged real-entry objects; this compatibility
control does not compose or execute their source bodies.
`refresh-pin.py --force-native-link` regenerates native BTF after an encoder
change by removing the owned build's `vmlinux.unstripped` target. Removing
stripped `vmlinux` only copies the cached BTF. `--linker ld.lld` can freeze a
baseline without the later native-variable metadata plugin; the default uses
the committed plugin wrapper. Record the encoder and linker used with the pin.

## Round interface

R owns the build and execution pipeline. The measurement reporter consumes
its full-cohort `functions.tsv` and the single guest's `console.log`.
It also accepts `--build` with a final compiler `build.tsv`
(`id`, `function`, `stage`, `reason`), adapting the build's first failure stage.
An intermediate `prepared` phase cannot supply a round result.
Compiler stages use the same names listed below; failure reasons are retained
as classes. The build adapter does not translate the retired generator stages.
Cluster reports group observed backend argument/return limits, stack limits,
unsupported builtins and register constraints across paths and line numbers.
Native entry stack arguments and aggregate returns have separate classes from
private call limits; unsupported native ABIs remain compiler losses.
The per-function table retains each concrete diagnostic unchanged.
`--previous REPORT_DIRECTORY` compares first outcomes for the same canonical
roots and writes `changes.tsv`. It reports compiler-candidate movement only
when both compiler tables are complete, and running movement only when both
reports have a measured execution result. A moved compiler failure is not an
execution gain.
In `changes.tsv`, `pending_load` denotes an emitted compiler candidate awaiting
guest evidence; `load` denotes a recorded load failure. They are distinct.
Compiler gains and losses are retained separately by function, so a net
increase cannot hide a lost compiler candidate.
The table has one row for every name in [canonical-executed.tsv](canonical-executed.tsv):

| Column | Meaning |
| --- | --- |
| `function` | Exact canonical root name |
| `first_failure_stage` | First failed stage, or empty for a candidate reaching the guest |
| `first_failure` | Stable failure class, or empty when the stage is empty |
| `detail` (optional) | Concrete diagnostic retained per function |

Stages are `extract`, `entry`, `slot`, `lower`, `link`, `entry_abi`, `codegen`, `open`, `resolve`, `load`, `substitute`
and `workload`. Entry/signature failures stay in the denominator. The producer
classifies failures from their real diagnostics, including opcode or section
conventions when relevant. Per-function reasons stay in the raw outcome table.
`entry_abi` is the final C++ validation of the surviving native export after
lowering and linking, before object emission. It stays separate from the
initial `entry` check and backend `codegen` failures.
`slot` records conversion to the runtime slot entry form. Reports group the
C++ pass's `slot_*` diagnostic codes while retaining each original message.
Recipes that perform that conversion within `entry` retain that stage.
`--cut-functions INVENTORY --cut-bindings BINDINGS` joins the C++ cut's
unavailable imports to canonical roots stopped at extraction. The report
writes `import-hubs.tsv` and shows the largest hubs alongside the stage table.
Counts are distinct affected roots per callee, not call sites; they can
overlap and include callees reached through a transitive closure. Other
cohorts, compiler candidates and retained denied definitions are excluded.
The unified guest records `UNIFIED_STOCK_LOADED` and `UNIFIED_PUBLISHED` at
the real-entry load and publication stages, followed by `COMPOSED_ENABLED`, `COMPOSED_REJECT`,
`COMPOSED_PROVIDER`, `COMPOSED_RESULT` and `COMPOSED_GUEST_EXIT` log records.
A rejection before stock load is a `load` failure. Once stock load succeeds,
publication or installation rejection is a `substitute` failure. Compiler
first failures already recorded in the table retain their original stage.

```sh
python3 experiments/m2-busybox-set/record-unified-round.py \
  --outcomes results/m2-unified-ROUND/functions.tsv \
  --guest-log results/m2-unified-ROUND/guest/console.log \
  --revision COMMIT --out results/m2-unified-ROUND/measurement --publish
```

The reporter joins guest-installed providers to the canonical roots. Native
fallbacks or a failed output/guest oracle receive a workload-stage failure.
An installed entry can be unexercised in this workload window; the exercised
count and compiled-call share are reported separately. End-to-end running
counts never come from a synthetic probe or a separate rebuilt provider.

`--publish` updates the headline and per-stage cluster table, and archives the
round in `docs/history/m2-busybox-unified-rounds.md`. The full class split and
per-function outcomes are `summary.json` and `end-to-end.tsv` under `--out`.
STATUS uses a compact table; the raw `round.md` and history retain the full
report. A checkpoint preserves the last completed running headline and labels
the latest table's cohort and unmeasured execution explicitly. Completed
reports retain their emitted-object count alongside stock admissions.
Large images and linked IR remain on the persistent canonical PVC path in
[canonical.json](canonical.json). Each round cites its actual guest image,
compiler and source inputs through the execution pipeline's raw artifacts.

While the unified compiler is still running, `--checkpoint` replaces
`--guest-log`. It accepts a snapshot of a partial build table, fills pending
canonical roots, and reports known first failures. Its own running result is
unmeasured; compiler candidates remain pending guest load. No synthetic entry
or second compilation is introduced. Its revision names the reporting
snapshot; the compiler recipe and identities remain in the producer's logs.
Round comparisons skip roots pending build in either table and report their
number separately; unknown outcomes are not compiler gains or changed failures.

```sh
python3 experiments/m2-busybox-set/record-unified-round.py \
  --build results/m2-unified-ROUND/build-checkpoint.tsv --checkpoint \
  --revision COMMIT --out results/m2-unified-ROUND/checkpoint --publish
```

For completed stock loads of those same compiler objects, add
`--stock-log guest-wire.log` to `--build ... --checkpoint`. The reporter
decodes the retained gzip console frames, checks their CRCs and joins case IDs
to compiler roots. Broken frames or incomplete verdicts stay pending. An
existing verdict table can instead be supplied with
`--stock-loads verdicts.tsv --stock-log guest.log`.
The verdict table has `function`, `accepted` (`0` or `1`), `failure` and
`detail` columns. Load rejections join the first-stage clusters; accepted
objects remain pending substitution. Untested objects stay pending load.
The running count stays unmeasured until the composed workload completes.
This mode requires a completed four-vCPU guest log and rejects duplicate
verdicts or verdicts for functions that did not compile in that build.
Comparisons report a stock-load delta only when both compiler and load
checkpoints are complete. Partial admissions cannot become a complete count
or an execution delta.
`resolve` records missing kernel BTF imports, incompatible extern types or a
missing typed-entry target. These occur before instruction verification and
stay separate from `load` rejections. The reporter derives that stage from
the retained libbpf diagnostic, groups function/variable imports separately,
and ranks missing function and forbidden-kfunc targets by failed roots.
Known global-call, argument-type and nullable-access verifier diagnostics
split the broad `other_verifier_or_interleaved` class; unknown messages retain
that class and every original diagnostic remains in `detail`. Stock reports
also record the number of native kfunc permission rejections.

For a C libbpf host-open audit, add `--host-opens opens.tsv` to
`--checkpoint`. Its columns are `function`, `opened` (`0` or `1`),
`failure` and `detail`. Join object paths from the C audit to the same build
table; do not rebuild providers. Failed opens have first stage `open`;
successful opens remain pending guest load, and unaudited objects remain
pending open. Compiler failures keep their original stage. Duplicate or
noncandidate verdicts are rejected. Complete paired audits report the host
open delta separately from compilation; partial audits keep that delta
unknown. Host open never supplies admission, substitution or running counts.
Use the stock-load checkpoint when those objects subsequently reach KVM.

R has completed native unified rounds on c58 (ten running), 5ed (eleven), a306 (fourteen) and 260 (eighteen;
see runtime/STATUS.md and the separately labelled STATUS.md result). The new
canonical cohort still needs its matching-source native round. The old census and route
counts remain in [history](../../docs/history/m2-busybox-two-pipeline-20261005.md);
[retired recipes](../../docs/history/m2-busybox-two-pipeline-recipes.md) retain
their diagnostic commands. `record-round.py` archives legacy diagnostics and
cannot update the unified headline. Arena compat isolates; it does not verify.

[Product Python findings](PRODUCT-PYTHON.md) record the removed drafts and
the orchestration-only replacement. A host entry inspection is not a round.
`report-python-restoration.py --out results/m2-ROUND/python` reports cleanup
paths that have reappeared in the checkout. It reads git paths and filesystem
presence, never source or IR, and does not gate compilation or execution.
Each `record-unified-round.py` report now records that snapshot under its
own `python/` directory and flags restored paths in the rendered round. A
snapshot failure is reported alongside the measurement without blocking it.

## Re-pinning and compatibility reloads

`repin-cohort.py --pin PATH --trace RAW_TRACE --inventory FUNCTIONS_TSV
--kernel-commit COMMIT --out RAW_COHORT --publish` joins the retained lossless
four-vCPU BusyBox trace to the matching C++ inventory, records persistent
artifact paths and archives the previous canonical table. Build inputs come
from the upstream LLVM LTO build; this reporter produces no code.

`reload-pinned.sh IMAGE BUILD_TSV OBJECT_DIRECTORY LIBBPF_A WORK RAW` loads
existing `ID__unit__closure.o` bytes, using the non-sleepable FENTRY component
flag for the L1 typed lease. It does not attach or substitute providers.
Images and rootfs stay in WORK, logs in RAW. The console drains before reboot.
A cross-image reload remains a compatibility diagnostic: project its roots
onto the new canonical table and leave unbuilt roots pending. Rebuild and
compose the new cohort before reporting end-to-end running. Call-relocation
failures belong to `link`, before verification. Import hub reports include
both function and variable BTF names.

The cohort publisher's optional `--native-addresses SYMBOLS_TSV` retains the
matching C++ symbol inventory as `native-symbols.tsv`. Consumers follow the
manifest's `native_addresses` field. It excludes ambiguous symbols instead of
assigning an arbitrary native address. Re-publishing derived metadata for the
same cohort preserves its table rather than creating a new cohort archive.

`--build` preserves `compiler_emitted` through later loader outcomes. A failed
libbpf call relocation is a link-stage loss after emission; it cannot erase
credit for the existing object. Round comparisons still separate compilation,
admission and running, and leave partial totals unknown. Retained older reports
without the emission field recognize the recorded libbpf relocation class.

## Incremental canonical image refresh

`refresh-pin.py` updates an existing private `whole_kernel/prepare.py` build
from committed kernel files only, retaining the prior config and build directory.
It calls upstream Kbuild/LLD, copies the image and optimized linked IR to the PVC,
and replays the native link for a map whose addresses match System.map. It produces
no source, IR transformation or provider object. For the current refresh:

```sh
python3 experiments/m2-busybox-set/refresh-pin.py \
  --work .build/m2-canonical-de109 --commit c775e673d --jobs 2 \
  --pin /workspaces/canonical/20261005-c775e673d \
  --out results/m2-repin-c775-20261005
```

Then capture the matching four-vCPU trace/features, use the C++ symbol/IR
inventories and C BTF reader, and publish with `repin-cohort.py`. Existing-object
reloads accept retained object basenames, the unified table's exact `object` path
and the frozen `ID__unit__closure.o` directory convention. Loading does not imply substitution.

The stock-load reporter also retains `UNIFIED_NATIVE_CONTROL` records from
R's guest. `before` and `after` are command exit statuses, and `equality` is
`cmp`'s exit status: zero means matching output. A native control with zero
bindings leaves compiled execution unmeasured, regardless of output equality.
The original records remain in the raw console and the parsed fields in
`summary.json`; they do not change admissions or the running headline.

`--pipeline-failure FILE` retains a scoped pipeline blocker (JSON `scope`,
`stage`, `failure`) alongside per-function results. A native-image boot failure
without `/init` or composed markers leaves running unknown; it is not assigned
to a function or to a different successfully booted image. The source command,
console and failure report remain in raw evidence.

The trace harness drains its serial tail for five seconds after trace collection
and `TRACE_DATA_END`, before reboot. Tracing is already off; this prevents the
observed truncated gzip/end marker without extending the workload trace window.

For a completed retained build from a prior cohort, use `--project-build`
with `--build --checkpoint` and, when available, `--stock-log`. The reporter
joins names to the current canonical table, records all excluded/missing roots
and the original input-stage totals, and leaves absent roots pending. Existing
objects and their source identities are unchanged; a projection does not
establish a fresh build of the current image. Explicit stock/open verdict
tables keep their existing exact-cohort interface.

`--canonical-manifest FILE` selects the compiler round's frozen matching-image
cohort, resolving its table relative to that manifest. Reports retain the
actual `canonical_cohort`; a concurrent publication cannot change the selected
denominator. The default remains the published canonical set. Keep a copy of
the table beside the frozen manifest, rather than pointing at a build directory
that will be reused for another round.

A composed guest may record trace_calls=0 when no total call census was taken.
The reporter retains the compiled-call count but labels executed-call share
unmeasured, rather than displaying an undefined ratio. The composed first-stage
table also retains native kfunc permission rejection counts. Older c58 counters
span controls/background calls; their native_imports=0 is an unmeasured
placeholder, not a measured native dependency count.

[KOperation ID drift](KOPERATION-ID-DRIFT.md) records an observed unchanged
INVLPG object admitted against compiler_barrier after an image refresh. A
cross-image load is compatibility evidence only; compile with the actual
runtime descriptor inventory before composition. Numeric stock admission
alone does not establish the intended effect. The original object is retained
unchanged, with both raw guest outcomes.

`measure-pin.py` completes a retained refresh: four-vCPU trace and CPU features,
C++ symbol/IR inventories, C/libbpf service IDs, cohort publication, unchanged
object reload and a canonical projection. Supply the frozen producer manifest,
compiler/tool paths and optionally a prior `--previous` report; `--help` lists
inputs. This driver generates no source, IR or ELF. BTF-reader stderr stays in
its raw log, rather than contaminating the operation-ID TSV observed in the
previous temporary driver. Successful guest copies are removed after reports;
raw logs and PVC inputs remain. Stock-load admission remains a checkpoint,
with no substituted or running count assigned to it.

For a native encoder update, pass `refresh-pin.py --pahole PATH`. An explicit
encoder selection regenerates upstream native BTF even if the kernel commit
has not changed, addressing the observed cached-vmlinux.unstripped failure.
The existing `--force-native-link` remains available for other native-link
updates. No verifier, source/IR generator or ELF post-processing is added.

Supply `--native-var-plugin PATH` with a plugin built from the frozen compiler
source to use the same binary for the image and retained-IR links. This also
regenerates native BTF; a shared plugin changing between links produced an
observed metadata mismatch during the dc7 refresh.
