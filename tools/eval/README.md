# Evaluation tools

`python3 -m tools.eval function-table` writes [the generated function table](../../docs/function-status.md)
from pytest `function_check` receipts and the existing `measure` outputs.
It runs no check, compiler or guest and imposes no acceptance threshold.
The pytest runner records each marked test automatically under
`results/function-checks/` and refreshes the page on completion; `measure`
also refreshes it after writing its result. `--watch` observes receipts from
already-running older producers. The documented test node IDs in
`docs/testing.md` declare rows, not verdicts. Missing receipts say `no receipt`;
missing identity/freshness fields say `unrecorded`. Saved legacy A/B command
and status pairs are read without executing them, and never supply an invented
commit or execution date. A skipped or interrupted test is not a pass.
The receipt retains setup/call/teardown, the first failure, runner HEAD and
draft paths, actual guest image paths/versions and fresh/retained stage use.
Subprocess observations join the same per-check JSONL journal automatically.
The kernel commit is unrecorded when the input image has no build receipt;
the current kernel checkout is never substituted for a retained guest's commit.
Measurement `repository` identifies the command's runner checkout, with an
explicit `repository_role`; it does not identify the input image's producer.
Fresh attempts snapshot the recipe's explicit `source_state` record into
`source_state_observation` in their saved config and report. This is a
configuration-time source observation, not an image build receipt. Resume
keeps that attempt's saved observation; legacy attempts remain unrecorded.
Retained republication copies the original receipt without consulting today's
checkout or tree source record.
Reports also display the attempt's saved `raw/image-inputs.json` observations,
including exact nanosecond timestamps. A current file that predates a raw
folder is not evidence that a historical attempt read it. Missing legacy
observations stay empty; report publication never fills them from current
image paths, and file observations alone establish no guest execution.
The generated table and CSV retain that repository role. A reporting
checkout's ancestry does not establish the compiler rules of retained input
images; later receipts without input-build evidence say `rules unrecorded`.
Accepted cohort references and scoped historical sources are declared in
`experiments/measure/function-table/config.json`, without verdict values.
An explicitly cancelled replay has its own lifecycle row; an exit code never
implies coordinator cancellation. Selected canonical A/B receipts cannot be
replaced by a newer different-cohort diagnostic. The command imports only
requested JSON members from retained raw archives into a small data cache;
automatic test hooks reuse that cache. Finite runtime controls and retained
component-container checks carry their scope, without whole-image promotion.
Historical performance CSVs and their configurations are linked when the
normalized performance function-check receipt is absent; recorded timings
do not manufacture a test pass. Verified shares display the measured fraction,
not the measurement job's pass verdict. Receipts predating `d5ace3408f` are
marked `old rules, not comparable`; later reads of retained inputs without a
recorded commit do not establish the new rules. Companion raw receipts may
supply explicit identity, image and retained-input notes; repair/publication
commits embedded in prose never fill a missing tested commit.
The same generated file leads with configured use-case records read through
`git show` at their publication commits. It links each configuration and raw
result, displays paired medians and ranges, and preserves experiment limits.
Record commits are not substituted for missing tested checkout identities;
policy/support-native and partial controls do not become whole-AOT results.
Partial evidence qualifies the displayed result itself (for example,
`functional recheck passed; full rung acceptance pending`). The raw verdict
is preserved. Receipt-specific qualifiers stay with their input cohort;
missing-receipt notes disappear when independent evidence arrives.
The page is a local generated publication; commit its changed rows through
the normal explicit-path Git workflow, without editing the results by hand.

`python3 -m tools.eval measure` measures the AOT image under
[docs/measurement.md](../../docs/measurement.md). Component census, W2
transactions and per-function census are diagnostics; their source, entry
and copy counts do not establish execution from boot.

The measurement config names the original C source inventory (`definitions`,
a TSV with `id`, `function` and `source`), the current compiler census
(`census`), the native ELF (`native_vmlinux`), AOT export options (`export`),
normal Kbuild options (`link`) and the paired KVM workload config (`boot`).
LLVM's decoded DWARF identifies C definitions in the ELF; source inventory
rows also identify original C roots restored by AOT. Assembly sources,
compiler-generated aliases and bodies absent from the ELF are excluded.
An explicit inventory `native_entry` can record a producer's symbol mapping.
Unmatched compiler receipts remain unknown. `native_source_root` and
`inventory_source_root` let the report detect the observed header-stub versus
winning-definition mismatch without changing which programs reach the tools.

`export` may be omitted when AOTALL already exported that compile;
`link.manifest` then selects its retained full manifest. `preparation` and
`export_records` name actual failure CSVs. The `live` command supplies
same-image publication/restore transaction receipts. Without that evidence
the live-replaceable count stays unknown. A missing running definition in a
partial transaction also stays unknown, so a passing selected component cannot
produce a whole-image total. The per-definition `live_cause` keeps missing
copy/load/publication evidence separate from observed unpublished or unrestored
copies. Positively loaded copies marked `retired_init_text` by the compiler
are omitted from resident replacement requirements; a definition with only
retired init copies has live value zero with that cause. Failed atomic
transactions record their publication and restoration
errors without treating every loaded function as intrinsically unreplaceable.
The live command's exit failure does not hide the individual arm receipts; an
AOT failure and a complete runtime result are reported independently. The command calls the shared AOT
export, link and KVM comparison tools and adds no admission decision. After
the paired outputs match, it reads tiers from the final ELF's embedded table.

The dated CSV starts with the six summary records and native causes, followed
by one `record=function` row per C definition. Numbered CSV parts stay below
1 MB. A directory with the same date holds config, status and the PoC report.
Each stage also writes `failure-classes.csv`, using those same original
definition rows and existing cause strings, sorted largest first. Observed
failures and unavailable per-definition evidence are distinguished in the
CSV and analysis. Unattempted boot/live stages are not counted as failures;
whole-stage command errors remain in `result.json`. This adds no admission
condition and does not change the six numbers or their counting rules.
New measurement and live attempts write `image-inputs.json` in their raw
folder with the kernel/ELF paths, sizes and make timestamps they read.
`--resume` compares those observations before preparing objects, reading
an ELF or overwriting the retained report. An in-place replacement that
changes a recorded size or mtime cannot reuse the old stages. Legacy raw without this
record remains available for retained-only reporting (`measure --republish`
for published rows, or `tools.eval.live_summary` for live receipts); current
files never backfill its missing observations. Size/mtime is an observation,
not a content digest, byte-equality proof or kernel execution claim.
The six counting definitions and all benchmark settings are unchanged.
Retained republication keeps the attempt's saved `measurement_rung`, never
today's tree label. Use existing `--rung` explicitly only to correct known
historical misfiling; missing old labels are not inferred from the current tree.

The config's `input_use` records declared cohort freshness (`retained`, `fresh`
or `unrecorded`). A freshly executed DWARF read does not make a retained
cohort fresh; command reuse is recorded separately in `stage_use`.
Raw commands and KVM output stay under `results/measure-<date>/`. The command
runs again that day only after another schedule item is marked done.
`--resume` completes reporting the latest attempt using saved stage outcomes;
it uses that attempt's saved config across UTC dates and does not rerun a
completed or failed guest. Optional saved-result diagnostic
joins use the `diagnostics` config and do not rerun a compiler or guest.

For A3d, pass `--rung <name> --config <that-rung.json>` (or set
`measurement_rung` in its config). Each rung has its own reports under
`experiments/measure/rungs/<name>/`, daily schedule and raw directory.
Its denominator is read from that configuration's ELF and C source inventory;
counts are never carried from another rung. Use each rung's native baseline,
compiler receipts and complete exports as soon as the rung is reached.

`python3 -m tools.eval --help` lists the census subcommands.
`python3 -m tools.eval baseline --help` lists the retained baseline subcommands.
The files in `whole_image/` and `baselines/` are importable library modules.
Historical replays keep their recorded inputs and outputs.
For example, `python3 -m tools.eval baseline summary --help` describes the
retained baseline comparison. Hyphens replace underscores in command names.

Fresh whole-image runs use the componentizer catalog and the source-image
compiler recipe:

```sh
python3 -m tools.eval run --component-config RECIPE.json \
  --kernel-build KERNEL_BUILD --component-output results/COMPONENT_RUN \
  --jobs 4 --batch-size 32
python3 -m tools.eval run --resume-components results/COMPONENT_RUN
```

The recipe names `source_ir`, `catalog`, `extractor`, `lowering`, `storage`,
`driver`, `packager`, `codegen` and the matching static `libbpf` archive.
`--component-catalog` selects another catalog for a fresh census. A recipe
beside `--kernel-build` is discovered automatically. Each catalog component
is compiled into one BPF object, with one program per entry and private
members inside that object. A compile failure or two failed load attempts leave the whole
component native and retain the compiler or verifier diagnostic naming the
failed member when one is available. There is no host call-dependency screen.

The KVM census attempts verification, then a trusted load after failed or
interrupted verification.
Only successful loads receive the corresponding tier. A load exceeding the
host deadline or crashing the kernel is recorded as a measurement failure,
separately from a verifier rejection; other components continue in fresh guests. The other tier is
tried in a fresh guest after an interrupted load. Reports keep each
component result and assign each function the weakest tier across its copies:
`verified`, `trusted` or `native`. Inlined private members follow their object.
Retained recipes without scope-option records stay explicitly unrecorded.
Raw compiler outputs, KVM logs and per-function/per-component tables remain
under the selected results directory. `--resume-components` reuses that run's
completed compilation groups and measured components. Frozen historical
replays and bounded diagnostics retain their existing formats.

`python3 -m tools.eval link-census` schedules compilation and checks in-place
bindings through the shared runtime. Reports and small extracts remain under
`archive/experiments/wk-whole-kernel/`; raw evidence remains under `results/`.

The change study uses `change_study.py`, `change_study_bindings.py` and
`change_study_update.py`. `evaluate_changes.py`, `native_change_study.py` and
`stable_compatibility.py` provide the existing evaluation commands.

Run commands from the repository root, for example:

```sh
python3 -m tools.eval run --help
python3 -m tools.eval link-census --help
python3 tools/eval/change_study.py --help
python3 -m unittest discover -s tools/eval -p 'test_*.py'
python3 -m unittest discover -s tools/eval/whole_image -p 'test_*.py'
```

The organization [report](../../archive/experiments/org-20261025/eval/analysis.md)
retains the pre-existing failures and the comparison with the original suites.
Historical snapshots retain their recorded compiler and data; replay resolves
the snapshot's source layout without replacing its compiler.

`binding_domains.py` measures syscall, object and asynchronous binding domains from retained whole-image inputs; its output is static evidence, not binding admission.

`whole_image/tiers.py` projects historical entry-census outcomes by each function's explicit
`verifier_scope_options` list (`A` through `F`). An empty list means no scope
option is recorded as required; an absent or invalid list stays `unrecorded`.
Neither value establishes the original fully proven definition. Source
admission, source closure and checked entry bindings have separate columns.
Historical entry-census reports retain the projection in their `tiers/` directories.
A standalone projection is:

```sh
python3 -m tools.eval tiers --source RUN/per-function.jsonl.gz \
  --entries ENTRY_RUN/per-function.jsonl.gz --out REPORT/tiers
```

Pass `--frozen results/p-preserve-native-imports-20261025/frozen-names.json.gz`
to project retained and lost bindings for both saved in-place name lists.
The full entry census includes those tables automatically; diagnostics do not.

`native_storage.cpp` diagnoses ordinary public data imports with the existing compiler storage/type/initializer predicate; it grants no binding permission. Build it against LLVM 18 with `clang++-18 tools/eval/native_storage.cpp $(llvm-config-18 --cxxflags --ldflags --libs --system-libs) -std=c++17 -O1 -o /var/tmp/rt-native-storage`. Its arguments are source IR, original native IR and an output JSON path. Run its real Clang controls with `RT_NATIVE_STORAGE_DIAGNOSTIC=/var/tmp/rt-native-storage TMPDIR=/var/tmp python3 -B -m unittest tools.eval.test_native_storage`. The `native_storage.py` reader joins those reports to retained plans and writes bounded CSV parts; `--help` documents its inputs. These host diagnostics are separate from runtime Session and rt session, and source-specific storage refusals are not installed-binding losses. [First whole-image readback](../../archive/experiments/rt-linking/readonly-storage-20261027/analysis.md).

The [mergeable-byte comparison and CSVs](../../archive/experiments/rt-linking/readonly-bytes-20261027/analysis.md) extend that diagnostic with target constant/unnamed-address properties and an exact byte-array candidate check on refused data-address leaves. Equal literal IR names do not establish identity; global unnamed_addr allows merging equal bytes, while local_unnamed_addr alone does not. The measured rule gains 25 configured allocation checks and fourteen image storage-subcheck passes without losses. Both frozen plan JSON outputs remain exact. The fresh full-C namespace plan still refuses its private inode table; no module or KVM execution is claimed.

`native_private_storage.cpp SOURCE_IR REPORT` inventories existing private-data shape descriptions and records whose extra LLVM byte arrays fit between complete C fields. Build it against LLVM 18 like native_storage.cpp. The [private-record comparison and CSVs](../../archive/experiments/rt-linking/private-record-padding-20261027/analysis.md) gain thirty conditional image source plans and two older frozen plans without losses, preserving all old descriptions, requests and public-data records. Shape eligibility supplies neither an original export nor read-only initializer/ABI admission; the actual source-built alias still reaches the retained value refusal. Session and rt session remain the public interface.

`native_private_values.cpp SOURCE_IR ORIGINAL_IR REPORT` compares the old integer/aggregate and existing original-allocation value predicates for described storage with the same exact IR name. Build it against LLVM 18 like native_storage.cpp. It grants no private alias, owner/type contract or installed binding. The [private-value continuation and CSVs](../../archive/experiments/rt-linking/private-values-20261027/analysis.md) measure 289 complete image private-value-subcheck gains without losses and retain actual source-plan results on the 3,707/current 1,997/historical 1,465 names. Session and rt session remain the public interface.

`native_private_values.cpp ... --addresses` also records current refusal leaves and direct data-target linkage/definition facts for private shapes and public definitions. It handles described declarations without assuming an initializer. The [data-address comparison and CSVs](../../archive/experiments/rt-linking/data-addresses-20261027/analysis.md) clear ten conditional whole-image private-value subchecks and four public-storage checks without losses, while retaining actual source plans on all frozen lists. The mode grants no original alias or installed binding.

Image preparation uses the queued `tools/aot/pipeline_run.sh`
and `tools/aot/tree.mk`. Run `make kernel-image RUNG=01-minimal`;
measurement consumes the tree's `inputs/measurement.json`.

`python3 -m tools.eval.catalog --out OUTPUT` lists tracked internal references,
literal references to experiment scripts from other directories, and study
materials (configuration, data or a raw-store pointer, and analysis). It uses
the historical experiment catalog together with current study entrypoints.
The CSVs record missing parts; no experiment is executed or result selected.
Commit subjects are written separately as a compressed text file for maintainers.

Shared workload implementations live in `tools/eval/workloads/`: application
services and cgroup publication, application timing, compilation workloads,
network upgrades, syscall attribution, and latency analysis. Their experiment
configurations and workload sources remain under `experiments/`; historical
script paths are symbolic links. Canonical module calls use, for example,
`python3 -m tools.eval.workloads.applications --help`.

The layout census separates executable scripts from C/C++ source inputs.
References are literal path/module mentions, not evidence that a call ran.
Material gaps concern locally named configuration files and data/raw pointers;
a missing name does not establish that a historical configuration never existed.
Symbolic links retained solely for old script entrypoints do not create new studies.

`configuration-candidates.csv` lists existing configuration snapshots at the
exact raw-store paths and configuration links cited by each analysis. It does
not infer a historical trial from a job number. JSON readability and the
presence of environment or credential fields are recorded without their values.
Compressed configuration snapshots count as local study configurations.

Add `--history-configs` to also list deleted configuration files from the
current main history. Git candidates identify the deletion parent and exact
original path; their contents are inspected without running the configuration.

`--retain-queue-records` moves clean submission/completion metadata to the
output raw store and leaves local reader aliases. Each study gets a
`raw-queue-records.csv` index; original measured values remain in their existing
tables. The private-index publisher preserves other staged and working edits.
Queue return codes describe the submitted commands, not kernel or workload acceptance.


The reference inventory includes named clients/models and private control-document paths. It lists candidate paths, including scientific workload identities and historical references, for content review. Compiler names alone do not imply internal coordination; earlier inventories retain their original search scope.

Historical experiment entry points locate the repository through the tracked `tools/jobs/__init__.py` marker. Local operational records are optional for root discovery.

Study material discovery includes compressed CSV, TSV, JSONL and result/receipt JSON records. A standard configuration may be an original workload input matrix (`config.csv` or `config.tsv`); relative report and configuration links preserve a single copy of historical content. Submitted command snapshots describe the saved request, while its original receipt and result files describe the outcome.

The [numeric summary](../../archive/history/source-layout-2026-11-30.csv) records each source-layout checkpoint. Host layout job 3123 recorded runner revision `35dde95dc632`; its [reference paths](../../archive/history/source-internal-references-dataset-inputs-archive-lookup-2026-11-30.csv.gz), [callers](../../archive/history/experiment-callers-dataset-inputs-archive-lookup-2026-11-30.csv.gz), [material gaps](../../archive/history/experiments-catalog-dataset-inputs-archive-lookup-2026-11-30.csv.gz), [linked setup sources](../../archive/history/configuration-source-candidates-dataset-inputs-archive-lookup-2026-11-30.csv.gz) accompany earlier snapshots in [archive/history/](../../archive/history/). Two retained table collections now record their analysis inputs: 60 tables and 2496 rows, including six tables with headers and no data rows. The input selection follows existing report links and preserves each table scope. Two earlier directory configuration gaps are resolved; one concurrently added study has its materials, and 40 configuration gaps remain. A separate lookup compared 59 named results directories against 255 retained indexes containing 262403 rows; matching rows and restored launch configurations were both zero. Lookup scope is explicit results-directory references in these indexes. Execution outcomes remain in their original receipts and analyses. The existing RT parent setup below data/ remains its single configuration source. Parsing and layout status do not establish guest execution.

The later [linked case settings](../../archive/history/configuration-source-candidates-linked-case-setups-2026-11-30.csv.gz) snapshot accompanies explicit setup links beside the Apache and Memcached result tables in the use-case directory guide. These entries refer to their existing case configurations; the broad report retains its other scopes. The snapshot records linked sources and JSON parsing status. It adds no guest execution.
