# Applying the approved host-test keep set

## Question and setup

Apply the October 31 TESTCLEAN-KEEP approval without weakening retained tests,
while preserving real KVM function checks and concurrent workstreams' drafts. The
operator explicitly resumed this cleanup on November 3. Work runs in the shared
`main` checkout, using `python3`.
No compiler, verifier, JIT, kernel image or runtime mechanism is changed.

## Selection and deletion

The original 270 keep entries all resolved against current code; all 206 pytest
node IDs were present in the baseline collection of 2,483 host items. Seven
approved direct lit wrappers duplicated pytest discovery of the same seven
single-test modules. Their keep rows now name the original pytest functions and
the wrappers are deleted. This preserves the same 270 behaviors as 213 pytest
items and 57 lit cases, without adding a collection filter. Non-selected
parameter combinations were physically removed; retained functions' bodies,
arguments and assertions match the pre-edit snapshots.

Unselected test functions, modules and lit cases were deleted. The lit registry
contains only the 47 retained compiler CLI helpers. Imported KVM fixtures and
helpers remain; unused definitions/imports and 11 unit-only C/C++ source fixtures
were removed. Seven ambiguous source producers used for externally prepared KVM
inputs remain. Independent review caught and corrected a helper-class pruning
mistake and the seven duplicate lit entrypoints before publication.

Thirty host tests containing other workstreams' existing uncommitted edits or new
files remain in place, unchanged. A further concurrently added non-keep census
case was removed only after its exact function was committed by its owner.
The final shared-tree budget is therefore 243 pytest items plus 57 lit cases,
300 total. The original approved list remains 270 behaviors; the extra 30 are
active drafts, not additional TESTCUT-authored tests.

## Validation

The commands and outcomes are recorded in `results.csv`; raw logs and JUnit are
under `results/testcut-applied/`. Host and lit execution run serially under the
existing Makefile lock. Existing backend and native encoder paths from the
call-boundary configuration are supplied for the native ABI checks. Four
component-epoch cases still require external prepared current/legacy libraries
and objects (`RT_COMPONENT_EPOCH_INPUTS`); they remain unchanged and are reported
as skips, not passes.

All 24 marked KVM function checks collect, including rung A/B, call boundary,
runtime publication/rollback and per-scope checks. No KVM workload is rerun by
this cleanup, and `/workspaces/.agent-state/full-test/functions.md` retains the
actual workload verdicts. Host diagnostics and collection establish no new
compiler/load, boot, publication, rollback or performance result. Initial guest
collection saw one transient hub enum diagnostic absent already from the saved
pre-edit source and subsequent HEAD; TESTCUT did not remove its function.

The first in-progress layout run passed 230 host cases, skipped seven, and passed
57 lit cases; its seven unresolved lit entries were the removed duplicate
wrappers already queued before migration. That intermediate result is retained
under `results/testcut-applied/diagnostic/` and is superseded by the final run.

## Conclusion and next work

The approved selection is applied physically, the shared host budget reaches
300, and KVM checks and their prepared-input dependencies are preserved. Future
workstream tests must replace an existing host behavior under the repository rule;
the remaining 30 drafts stay with their owners. Real functional progress remains
the existing rung and runtime/live checks, with their current incomplete/failing
results unchanged by this cleanup.

## Epoch input recovery, November 3

The four epoch skips from the cleanup run are now reproducible host checks.
The original experiment's `/workspaces/v-inputs/component-epoch-20261028`
directory and raw input archives were absent. Git still contains the actual
pre-epoch component implementation (`85862476d829be3e3f4dff7674a5c18ee9d1740f`,
the parent of `c984c2c37b`) and the recorded SDK
`dd63794408383f2a271afeaceff0c5d4d4438e72`. No substitute library or mocked
interface was created.

The historical `runtime/link/` sources and SDK headers/tools were extracted to
node scratch, without another checkout. The historical `build_library()` built
the real old library against that SDK; the existing production `build_library()`
built the current library. Both original descriptor objects come from
`runtime/tests/component_epoch_versions.bpf.c`, compiled with Clang 18, once
normally and once with its existing `CALLBACKS` define. The first SDK extraction
omitted `tools/arch/` and failed at `asm/errno.h`; restoring those original SDK
headers fixed preparation without source or compiler-flag changes.

The reusable four-file host bundle is retained at
`/workspaces/TEST-inputs/testcut-epoch-host/`: `libcomponent.so`,
`old-libcomponent.so`, `first.o`, and `callbacks-first.o`. Set
`RT_COMPONENT_EPOCH_INPUTS` to that directory. Its current library was built
from the working checkout at HEAD `9d1a95d499ef7229c3b595b6813bd3fcb0dacaa3`;
this identifies the working environment, not a claim of a clean source tree.
Raw input identities, preparation output, focused JUnit and kept-set logs are
in `results/testcut-epoch/`.

All five original component-epoch host cases pass, including the four previously
skipped cases. Independent read-only review confirms that the old library has
the ordinary required exports and truly lacks epoch exports; existing handling
returns `EOPNOTSUPP`. No test, runtime implementation or keep entry changed.
The complete keep-set rerun passes: 213 host pytest items with zero skips, plus
all 57 lit cases. See [results.csv](results.csv).

These checks open the actual ELF descriptors and libraries on the host. The
native descriptors are not executed. This bundle has no kernel module, boot
image or guest rootfs, and establishes no new KVM migration, publication or
rollback result. The existing real-workload owners and function table retain
those acceptance results. Rebuildable extraction/build scratch is retired after
publication; the small reusable host bundle remains.


The final default collection initially encountered another workstream's uncommitted
`minimal_components.h` edit using `llvm::json::Array::erase`, unavailable in
LLVM 18. Its existing owner corrected that implementation; TESTCUT changed no
compiler/runtime file. The failed collection and successful retry are retained.

Meanwhile three new syscall host tests remained another workstream's drafts. Seventeen
previously protected unselected host items had now been committed unchanged in
six modules (`test_layout_populations`, `test_static_roots`, `test_bisect_imports`,
`test_bisect_inputs`, `test_entry_instruction_formats`, `test_scope_results`).
Those modules and their private helpers were removed after independent review
found no KVM, retained-test, production or dynamic-path dependency. No foreign
draft was modified. Final default collection succeeds with 229 host pytest items
plus 57 lit cases, **286 total**, including 16 remaining foreign draft items.
All 24 marked KVM function checks remain in the collected guest set; none was
rerun as part of this follow-up. No kept test body or assertion changed.

## Recount after concurrent additions, November 3

The reported 244-host snapshot was superseded by the subsequent cleanup and
other workstreams' changes. This follow-up's initial default collection at
`59c731ccd6` succeeds with **228 host pytest items + 57 lit = 285**. Every
approved keep entry remains. Relative to the earlier 243-host record, the added
nodes are `tools/aot/test_rung.py::test_source_rebuild_keeps_one_cohort_and_valid_tool_cache`
(introduced by `3b353bdb46`) and
`tools/componentizer/native_set/test_native_memory_contracts.py::test_scalar_fragment_read_contract`
(an uncommitted foreign draft). The 17-item cleanup in `d6bf0902e4` remains
applied: 243 - 17 + 2 = 228. No further deletion is needed for this snapshot.

Correction to the previous follow-up's attribution: its three extra host items
were the two nodes above and the one syscall-binding case, rather than three
syscall tests. That syscall case is no longer collected. This correction does
not change either historical collection log or any test result.

Current host execution uses the recovered real epoch input bundle and the native
compiler/encoder paths from the existing call-boundary configuration. Execution and the pre-publication count extracts are in `results.csv`.
A fresh post-publication collection is retained under `results/testcut-recount/`
before this follow-up ends.
Other workstreams' pending tests and implementation edits are preserved.

This full host run passes all 228 items with zero skips and four passing
subtests; all 57 lit cases also pass. The run uses the documented real inputs
without modifying tests or source. The final end-of-turn count is checked again
after publication rather than inferred from these execution results.


## Shared result I/O cleanup, November 19

Question: can repeated evaluation CSV writers and saved-JSON readers delegate
to their existing shared implementations without changing result bytes,
error behavior or the frozen compiler/kernel? This step touches host result
I/O only. No image, configuration switch or guest is executed.

The source of the historical 89/143 count is the November 4 engineering
summary. It is not a current count of open duplicates. The retained ONECODE
inventory has two remaining historical references, including a retired hash
helper; it is not a live list of eighty-nine pairs. This step therefore
records the concrete surviving implementations and never claims seven of
those original rows closed without a mapping.

| Class | Consolidation | Production file lines, before → after | Test-file lines, before → after | Focused result |
| --- | --- | ---: | ---: | --- |
| CSV | Four scope callers delegate to existing `scope_failures.write`; five serializer bodies become one | 964 → 956 | 1563 → 1596 | One existing node passes, 0.37 s |
| JSON | Three callers reuse `scope_interval.read` for text or `hub_checks.read` for binary; five parsing bodies become two distinct contracts | 1462 → 1459 | 1650 → 1674 | Same existing node passes, 0.42 s |
| CSV extension | Snapshot, native/callx reports, module readiness and hint triage reuse the same writer; five more serialization bodies removed | 935 → 929 | 1754 → 1773 | Existing node passes, 1.51 s, after correcting the size fixture |

Per-file counts and exact parent/after commits are in
[merges-20261119.csv](merges-20261119.csv). These are complete file line
counts, not a claim that all code removed was duplicated. The production
change is −8 and −3 lines; tests grow by 33 and 24 lines to preserve edge
contracts. Other shared edits between commits are not attributed to these
merges. The original live snapshots and the later per-commit counts remain
in raw; immutable Git parent/commit counts are the table's reference.

CSV controls cover field order, quoting, multiline values, extra-field
errors, empty-table outputs and both existing post-write 1 MB error policies.
No new cap is added. JSON controls keep binary UTF-16 acceptance distinct
from text decoding and preserve `Pending` with the original exception cause.
One existing measurement-output node contains the focused controls; no host
item was added. `make -n test` retains the shared pytest entry.

The committed real-time `report` phase re-derived twenty original job 1403
arm records from their retained metrics/configuration/pinning files, without
booting anything. The generated CSV matches the published arm extract byte
for byte. Serializing those same records through each of the four merged
writers also matches byte for byte. `csv-merge-rows.json`, the regenerated
arm table, all four outputs and command logs remain under
`results/test-framework-cleanup-20261119/`. This is result-format and retained
raw evidence, not a new real-time measurement or kernel execution claim.

The enum host control now follows the standalone verifier boundary; its
original failed expectation is archived with source. Five negative graphs
are refused by the existing offline comparator, while all five same-name
production imports still succeed and are explicitly recorded. Neither this
cleanup nor a passing host test upgrades that production limitation.

The extension preserves the native/callx reports' 1,048,576-byte limit and
the other reports' decimal 1,000,000-byte limit, including their original
exception types/messages and post-write files. Its first test used a value
above the decimal limit but below the binary limit and failed as expected
for that fixture error; the fixed fixture exceeds both. Empty explicit field
lists retain their different behavior, and hint triage still creates parents.
`csv-more-rederived/arms.csv` is freshly reduced from the same twenty retained
metrics/configuration/pinning triplets. Each of the five new callers emits
the complete published arm table byte for byte; `csv-more-rows.json` and the
five output files retain this proof. Copied pair/summary files are not used
as reduction evidence. Per-commit counts exclude unrelated shared edits.

Measurement metadata is also corrected in `596849f10c`: `repository` is
explicitly the measurement runner checkout. The old root-parent source-state
guess is removed. A fresh attempt snapshots its recipe's explicit
`source_state` into `source_state_observation`; resume uses only that
attempt's saved snapshot, and legacy missing metadata stays null. These are
configuration-time source facts, not an image producer certificate. Two
existing controls pass in 1.38 seconds, with synthetic inputs and mocked
guest stages. Historical records are not rewritten from today's mutable
tree, and the six measurement definitions are unchanged.

The display repair in `e7e8b5858c` reads only an attempt's saved
`raw/image-inputs.json`. File times before an old raw folder, or a separate
component run's image observation, cannot identify that measurement's input.
Legacy missing observations stay empty. `3a176d5691` qualifies the minimal,
network and isolation report annotations accordingly, preserving every
size, timestamp, raw reference and measurement value. The briefly shared
mtime-inference helpers and extra collected test came from CONFIGS; the
corrected control is folded into the existing resume item.

Three further report adapters now reuse `tools.eval.measure.read` for
plain/gzip inputs (`70a98ad16d`). Bytes, replacement-decoded text and binary
JSON decoding remain separate caller contracts. The focused control exposed
a pre-existing missing import of `rebuild_snapshot.packed`; `8c2b5d8afc`
uses the existing scope writer, preserving its historical current-time gzip
header while existing scope callers keep zero timestamps. Its removed source
snapshot and multi-image replay branches were not restored or run. The shared
CLI help imports successfully. The adapter control passes in 1.57 seconds;
all three readers also agree on twenty original metrics records, read in
parallel, in `input-reader-retained.json`.

The three caller files total 1,228 lines before and after the complete reader
and import repair; the read consolidation alone is 1,228 → 1,225 and the
import repair adds three lines. The canonical scope writer's line count is
unchanged. Associated test lines grow 1,810 → 1,832 across those two commits.
Per-file counts for the read consolidation remain in the CSV; this is reuse
of three parsing branches, not a final three-line net reduction.

The combined affected host subset passes 30/30 in 1.76 seconds: all 27
measurement items plus three component interruption/measurement controls.
Those guest callbacks are mocks; no KVM, image, source export or unit build
occurs. Collection remains 331/628, with 297 guest items deselected, in
1.50 seconds: 300 integration items plus 31 standalone Python controls.
This supplies no new full-root passing result.

`bc1bae30a5` removes a separate raw-retention defect from the existing
runtime measurement table writer: a shorter extraction previously unlinked
obsolete output pages, and changed pages overwrote their predecessors. A
changed table now moves intact to `NAME-previous/NNN/` before the new pages
are written. Current pagination, field ordering and 1,000,000-byte limit
stay unchanged. One existing host item passes in 1.55 seconds, covering
unchanged, shorter, longer and oversized replacements with all old bytes
preserved. A real twenty-row arm table is written, shortened to ten, then
restored to twenty: both prior tables survive and the final table equals
the original. `retained-pages-data.json` and its CSV folders retain that
data-only proof. The raw kernel/guest inputs are untouched.

The compressed-output class (`642208e645`, completed by `0b4a47b3dd`)
replaces six copied compression/serialization branches with the existing
implementation moved to `tools.common.write_packed`. Callers explicitly
retain JSON key ordering, raw bytes, parent-directory creation and gzip
timestamps; the follower still owns its atomic temporary-file replacement.
The first adapter subset passed 3/3 in 1.73 seconds, but a separate fresh
library import exposed a dependency on a report-local module search path.
Moving the one writer into the common host-I/O module fixes that regression;
the same subset plus its independent-process import passes 3/3 in 1.87 seconds.
Both the diagnostic traceback and the passing output remain in raw.

Eight adapters serialize twenty original metric documents in parallel, with
160 outputs retained. Seven deterministic writers match complete compressed
bytes; the historical matrix writer preserves its nonzero current-time gzip
header and matches the complete decompressed payload. The proof is
`packed-retained-data.json` and its data directory. Production file totals
for this complete consolidation are 2,838 → 2,842 (+4); test lines are
1,881 → 1,917 (+36). This shares the implementation while retaining caller
policies; it does not reduce the total lines of those files.

The CSV serializer is likewise moved intact into `tools.common.write_csv`
in `6e9250fa09`. Its old `scope_failures.write` import alias stays available.
This fixes the same newly introduced library-import dependency for module
readiness and the native/callx report helpers. Complete production file
totals for this relocation are 2,208 → 2,211; test lines 1,924 → 1,935.
All nine current report callers emit the actual twenty-arm table byte for
byte (`csv-final-rows.json`). No empty-table, field, quoting or existing
size-limit policy changes.

`5831105f49` completes the source-role fix downstream: the generated
function table labels receipt checkout roles, and its CSV exports retain
the role field. A reporting checkout's Git ancestry no longer certifies
retained input compiler rules. Later receipts without input-build evidence
say `rules unrecorded`; the historical pre-boundary timestamp qualification
remains. The focused existing node passes in 1.49 seconds. A subsequent
combined run also exercises the actual CSV export of this role.

Final affected host confirmation at `6e9250fa09`: 30/30 passed in 1.97
seconds, including independent library imports, role display/export,
compressed and CSV contracts, and prior-table retention. This is the
affected subset, with mocked component guests. All raw failures and prior
outputs remain. The original 89/143 historical mapping is still unavailable;
the concrete class and per-file ledger records this batch's changes without
claiming a current total of open duplicates. This batch changes no paper,
design, benchmark settings, compiler, kernel or image.

A generated table preview is retained in raw only; the committed
`docs/function-status.md` was not replaced. The preview exposes a historical
label/path disagreement: `04-isolation/2026-11-12-07/stages/verification/`
has saved `measurement_rung=01-minimal` and is selected for the minimal
verification row when newer minimal verification is unknown. That config
label does not establish an image identity, and current file times cannot
resolve it. The preview is a reporting diagnostic, not new minimal coverage.
The retained-label reconciliation is handed to CORE and CONFIGS. Final root
collection still selects 331/628 items (297 guest deselected), 1.49 seconds;
the full-root execution result remains historical.

The next concrete class is completed in `4858f6f230`: seven gzip JSON-lines
read loops in four scope modules share `tools.common.json_lines`, retaining
streaming instead of decoding a complete file before its caller can act.
List returns, field projection, false-record skipping, duplicate-ID errors,
completed-baseline matching and `Pending` causes remain at the caller.
Production file totals are 1,029 → 1,027; test lines 1,960 → 2,007. The new
stream-order control requires a duplicate-ID error to precede a later damaged
record, so an eager replacement would fail it.

Its first host run stopped before the new helper at a concurrently added
launcher control importing retired `prepare_tools`; KOPS repaired that
independent import in `b737c1b859`. The initial traceback is retained as
`json-lines.log/xml`; after that fix the existing node passes in 1.77 seconds.
The complete affected 30-item subset then passes in 1.93 seconds
(`after-json-lines-subset.log/xml`). These are host controls with mocked
component guests. Seven parser sites become one implementation without a
new collected test or compiler/verifier condition.

Twenty original metric payloads are encoded as retained JSON-lines data and
match the common stream reader, the existing list readers and image-field
projection (`json-lines-retained.json`). The indexed context/ranking policies
use synthetic fixtures because metric payloads carry no source-function IDs;
that scope is explicit. Original metrics are untouched, and this data-format
proof establishes no kernel result. The preceding handoff's JSON-lines NEXT
item is therefore complete; historical label reconciliation remains open.

### Remaining format policies and support-module split

The later November 19 batch retains the same shared setup and frozen inputs.
It moves two extra-field-ignoring CSV sites onto `write_csv` with explicit
`extrasaction='ignore'` (`3ec9510e99`); the default still raises. An actual
ready-report flow runs against synthetic inventory/selection data with its
verification callback mocked, checking the emitted header and omitted extra
fields. Its existing node passes in 1.80 seconds.

`0f223ce0c2` shares table formatting through `write_csv_stream` for direct,
buffered and byte-returning outputs. Existing publication policies remain:
the buffered report checks its original byte limit before opening the target,
so oversized or malformed input preserves prior output; a direct writer
still leaves its valid prefix on a later row error. Required versus inferred
headers, empty field lists and UTF-8 byte counts remain unchanged. The
existing node passes in 1.80 seconds. Fresh reduction of the twenty original
metrics/configuration/pinning triplets matches the published table; direct,
buffered and returned bytes match it, while saved/ready emitters match the
projection of its real cycle/image fields (`csv-policy-retained.json`).

`dc63418a14` moves six private assertion methods verbatim into
`test_measure_io.py`, inherited by the existing `Measurement` class. All
27 public method bodies and node names stay unchanged; the support module
collects zero separate items. `io-support-move.json` retains exact source-text
comparisons. The first commit attempt failed because the new file had not
yet been added to Git; the host run started then is retained as a working-tree
diagnostic (27 passed, 1.89 seconds), not committed-revision proof. After
registering and committing the new file, the same module passes 27/27 in
1.87 seconds. CORE independently verified the move and assertion sensitivity
in `efbbf94fe4`. Root collection remains 331/628, with 297 guest items
deselected, in 1.50 seconds. No selection flag or extra test item was added.

Ten further gzip JSON-lines reads in saved/ready/body inventories and record
summaries use the shared streaming reader (`8e9a8e074a`). False records,
exclusions, requested order and existing matching checks stay at the caller.
The ready-report mock flow now covers false inventory entries, exclusions
and explicit selection; its node passes in 1.82 seconds.

`1ead033f94` shares row-only encoding for two paginators. Their old 900,000
and 990,000-byte chunk rules remain distinct, as do their post-write and
pre-write failure effects. Unicode fixtures verify actual byte counts and
the different page counts, with exact emitted bytes. The existing node passes
in 1.88 seconds; both paginators and row-only mode also match the twenty
real arm records (`row-pagination-retained.json`).

`01e5affb61` moves gzip JSON decoding into common host I/O, retaining strict
text decoding and binary JSON's UTF-16 acceptance. Scope/ranker aliases and
`Pending` causes stay intact; independent library imports no longer depend
on another report setting a search path. The node passes in 1.78 seconds,
and nine API surfaces return the original twenty metric payloads
(`packed-read-retained.json`). These are nine interfaces to the shared
decoder, not nine independent implementations or guest executions.

| Group | Complete production-file lines, before → after | Test-file lines, before → after |
| --- | ---: | ---: |
| Extra-field CSV policy | 512 → 511 | 2007 → 2046 |
| Buffered formatting | 666 → 671 | 2046 → 2082 |
| Assertion-module move | No production change | 2099 → 1811 + 304 |
| Inventory streaming | 466 → 463 | 304 → 309 |
| Row-only encoding | 654 → 656 | 309 → 338 |
| Packed-reader relocation | 1766 → 1771 | 338 → 345 |

These per-group Git snapshots overlap shared files; do not sum them as a
repository-wide reduction. Imports and explicit policy handling can increase
complete file lines while removing copied serialization bodies. Concurrent
receiver controls between commits are not attributed to this batch.

Final affected subset: 30/30 passed in 1.89 seconds (`final-io-policies.log/xml`),
with committed source and mocked component guests. A transient shared Git
index lock delayed the data-ledger commit; it cleared without deletion and
the ledger was committed immediately after retry. The report records that
overlap rather than assigning the test to the later ledger commit. No new
full-root execution, image, unit, compiler or kernel build is claimed.

The performance observer also had a copied RIP-to-symbol counting loop.
`e9c818379e` moves that existing loop into `symbol_counts`, shared by the
standalone symbolizer and driver. Both original fork captures replay through
the actual driver with guest/current-input access blocked and affinity
mocked: 1,424 Native and 1,600 compiled RIPs reproduce byte-identical
histograms and unchanged timing values. The existing profile's interpretation
is qualified separately in its report; this adds zero samples or measured
workloads. `fork8-shared-driver/result.json` retains the proof.

CORE's import follow-up exposed an omitted consumer: `scope_interval` still
failed a bare import with `ModuleNotFoundError: subprograms`. `276e977384`
adds the report directory using its existing sibling-module convention.
The existing support assertion now launches each of nine imports in a
separate process; imports in one combined process could otherwise plant
search paths for later modules. The affected existing item passes 1/1 in
2.26 seconds (`interval-independent-import.log/xml`), with no new collected
item, guest or build. The prior eight-import result did not cover this
consumer. Production file length grows by one line; the support file shrinks
by four lines. This focused follow-up does not replace the full-root result.

### Remaining saved-report streams, November 19

Question: can report and publication readers use the existing gzip JSON-lines
stream while preserving their selection, error and publication behavior?
The [host configuration](host-io-config-20261119.json) names the affected
subset, data sources and limits. The kernel and compiler remain frozen;
this batch builds no image or kernel unit and starts no guest.

Nineteen report/publication modules now delegate 27 further compressed
record-reading sites to `tools.common.json_lines`. This is the number of
changed sites in this batch, not a current repository-wide remainder. Plain
text, archive members, compiler drivers and embedded historical overlay
strings are outside this batch. Each caller retains its existing false-row
filter, duplicate policy, field projection and error handling.

| Change | Related production files, before → after | Support file, before → after | Focused outcome |
|---|---:|---:|---|
| Report streams, `ee35a4dd1a` | 513 → 509 | 341 → 443 | Initial fixture failed, 2.27 s |
| Fixture correction, `4784a20d80` | unchanged | 443 → 447 | 1 passed, 2.16 s |
| Saved census/arguments, `3894fa4f4c` | 1377 → 1376 | 447 → 481 | 1 passed, 2.29 s |
| Retained publication, `a60df4999d` | 828 → 826 | 481 → 491 | 40 passed, 8.34 s |

The first failure was an empty synthetic retained summary passed to the
existing row-inferred CSV writer. The corrected fixture supplies a retained
cohort; production empty-table behavior is unchanged. Its original failure
stays in `report-json-lines.log/xml`. The passing controls exercise complete
scope-candidate, compiler, indirect-call and argument report entry points,
including false-record filtering, Unicode/quoted names, sorted shard
overwrites, preserved incomplete-census errors, duplicate-name errors and
malformed-context recovery. The publication reader also excludes a later
unpublished batch and retains its old prefix-count mismatch error. These
inventories are synthetic; they establish host reader behavior, not compiler
admission or execution results.

The final command selected all 27 measurement items and all 13 existing
component-census items, giving **40 passed in 8.34 seconds**. Earlier 30-item
commands selected only three component-census controls. This broader subset
ran existing host LLVM/C fixture controls and mocked guest launchers; it is
neither ten new tests nor a full-root run. This batch adds zero collected
items and leaves the older full-root result historical.

Four original caller-observer streams also decode identically through the
old text-gzip path and the shared reader: 96, 68, 68 and 84 records. The full
record comparison, without projection, is retained in
`results/test-framework-cleanup-20261119/report-streams-retained.json`.
These are saved observer records, not actual report/census inventories,
fresh samples or a long performance profile. Conclusion: the host report
reader class is consolidated with its distinct caller policies preserved;
no new kernel verdict or performance ratio follows.

The follow-up adds two tier-projection sites and two archive/partial-report
sites to that same reader. Together this turn changes **31 sites in 22
report/publication modules**, plus the shared helper's file-object docstring.
Tier formulas, completeness flags, recorded verdicts and the six measurement
definitions stay unchanged. `3a1280b356` preserves the 4,000-row page boundary,
last-entry overwrite order, duplicate-name-before-later-malformed error and
the partial page left before a bad source/entry join. Its first fixture
incorrectly expected completeness to gate `tier()`; the existing function
groups the recorded option list independently. `bd70e65430` corrects that
expectation and checks the separate completeness flag stays zero. The
original 2.23-second fixture failure and corrected 2.21-second pass both stay.
Related production file lengths are 174 → 172; support grows 491 → 534.

`8629f22898` reuses the same reader with `BytesIO` gzip input in the compact
archive formatter and with paths in partial hub reports. Text decoding,
compact field order, uncompressed output bytes, zero gzip timestamp and
caller-owned buffer lifetime retain their original behavior. The existing
item passes in 2.38 seconds. This import introduced a directory-outside-root
dependency regression in `retention`; `810646666d` fixes its project-root
bootstrap. An isolated Python process with only the report directory supplied
now imports and calls it from a temporary working directory, 1 passed in
2.29 seconds. No production verifier or compiler check is added. The decoder
class's related production totals are 1156 → 1154; the bootstrap changes
retention 234 → 236. Support grows 534 → 550, including both controls.

After these changes the complete affected measurement module passes
**27/27 in 2.27 seconds** (`tier-archive-final-module.log/xml`). The existing
archive-resume item also passes in 1.56 seconds. That item exercises actual
ZIP members and preceding changed attempts, using synthetic temporary logs.
The existing bundler retains preceding archive versions and all merged log
bytes before retiring their directory representation; this batch changes
its import dependency and compact decoder, not that archival behavior. No
project raw directory was bundled, moved or removed by this workstream. The final
module run and archive control add zero collected items, leave the full-root
confirmation with its owner, and establish no kernel execution result.

### Streaming archive metadata order, November 19

A focused host fixture exposed a behavioral defect beyond formatting:
`previous_reports` discarded a matching historical baseline when its tar
identity member preceded its summary. The same metadata was selected with
the opposite member order. The existing archive-resume item now includes
the reproduction, with no new collected test. On `5a08772a24` it selects
only two of three eligible synthetic baselines and fails in 1.55 seconds.

`c4c3ea8539` keeps an earlier identity member's compressed bytes until a
summary needs them. A summary's own comparison context still takes
precedence, so an unused malformed identity remains unused. The original
diagnostic, benchmark, future-run and mismatched-context filters remain.
Direct saved summaries still supersede their archive, and direct text
decoding and archived binary JSON decoding retain their distinct contracts.
Both the ordinary archive directory and externally bundled streaming history
are covered, including the existing gradient reader's nested-archive path.
The affected two-item module passes in 1.59 seconds. Logs are
`history-order-red.log/xml` and `history-order-fixed.log/xml` under the existing
cleanup raw directory. This is synthetic transport evidence, not a newly
measured historical result; no raw, measured value or six-number definition
is changed. The frozen compiler and kernel are untouched.

The follow-up exposes a separate partial-record defect in
`previous_source_report`: an existing canonical-source field prevented
recovery of a missing image-comparison field. The returned record then
raised `KeyError: comparison_inputs` at the consumer. Conversely, recovering
canonical-source context replaced an image comparison already held by the
summary. The existing private history control now covers all four missing-key
combinations in both direct directories and tar archives, including an
identity containing only the source fields needed for recovery.

On `b524d12a2d` the reproduction fails in 1.58 seconds. `2daec5c516` recovers
each missing field independently and leaves present fields unchanged. Fully
described summaries continue to ignore an unused malformed identity; a
partial record with no recoverable identity remains unknown. The affected
two-item module passes in 1.58 seconds (`history-context-red.log/xml` and
`history-context-fixed.log/xml` in the same raw directory). These are
synthetic metadata fixtures, with zero new collected tests, kernel runs or
measurement definitions. No historical summary or measured value is rewritten.

Candidate-skipping controls then exposed a regression in that first repair:
a newer summary whose recorded source differed from the query could cause
an unnecessary read of an unusable identity, blocking an older matching
summary. `72835c9b4f` reproduces the `BadGzipFile` in 1.64 seconds. The final
reader (`e001dea792`, rebased as `dce6581544`) applies the original source
match before recovering image context, and reuses one retained identity
lookup. It also skips image-field decoding when a recovered source is
different or unrecorded. Required malformed metadata still reports its
failure; unused metadata is not decoded.

Six nonmatching-candidate cases, across both directory and tar storage,
join the eight missing-key cases and the unrecoverable-record control. The
affected two-item module passes in 1.46 seconds
(`history-candidate-red.log/xml`, `history-candidate-fixed.log/xml`). The
first partial-record repair and its regression remain in the record;
neither earlier focused pass is presented as covering these later cases.
There is no new public test, compiler/verifier check or kernel execution.

### Retired evaluation commands and historical help, November 19

The evaluation registry still advertised `cache`, although `cf5fc66478`
removed its implementation. A direct `cache --help` diagnostic therefore
raised `FileNotFoundError`; this initial diagnostic exists in the turn's
tool output, not a separately retained pre-fix log. `83287cc4d4` removes
the dead registration and the code map's nonexistent `cache_budget.py`
entry. The surviving `test_cache.py` keeps its selected-image input controls;
its map description now names that behavior. No cache is restored.

Separately, `context-report --help` attempted to read the historical saved
state before parsing help. On a populated tree it could instead write the
historical report. `48c01cd468` parses standard help before any state access.
The original two-path and saved-state modes, their report body and their
historical counts remain unchanged. Synthetic controls stop at the first
table emission to check both input handoffs without generating those counts.

The existing private measurement I/O helper launches four real help commands
in parallel: evaluation root, tiers and context report exit zero; the retired
cache command exits two through argparse, without a traceback. No public test
is added. On committed source, the first focused item passes in 2.47 seconds;
after both fixes the complete affected measurement module passes **27/27 in
2.38 seconds**. Raw dry runs, logs and JUnit are under the existing cleanup
directory as `retired-cache-entry*` and `evaluation-help-final*`. This is host
CLI evidence, with no guest, compiler or kernel build, runtime publication,
fresh measurement or change to the six definitions. Full-root confirmation
remains with its owner.

CORE then identified eight additional stale code-map links. Two obsolete
cache qualifications were removed in `cbde1b427a`; the source-snapshot helper
and its control were removed in `32d85fdc13`. Their four live rows are removed.
The field-ownership checker moved in `e22d46f644` and the enum control in
`87ada08d21`; their links now name standalone `verifier/` files. The source
control and fixture removed in `c18eba53b7` now link to their existing archive,
explicitly excluded from product builds and test discovery. A one-time review
of these eight references is saved as `retired-module-map.json`; it confirms
four retired rows absent and all four moved targets present. No fixed link
checker, restored check or compiler change is introduced. The map correction
is `69a527f4f1`, rebased as `d773679ef5`.

### Shared report serializers after the retained write-ups, November 19

After handing off case studies 3/4 and the performance evidence cards, this
batch takes up the subsequent duplicated-framework-code task. The question
is whether remaining repeated file/stream serialization can use the existing
implementations without changing saved bytes or the caller's policies. It
adds no wrapper or separate pipeline, and touches no compiler/kernel source,
image, benchmark command or measurement definition.

`029bcb8617` replaces **30 pure JSON gzip file-write sites in 22 modules**
with the existing `tools.common.write_packed`. All retain `parents=False`;
callers that previously used a current gzip timestamp pass `mtime=None`,
while zero timestamps and sorted-key choices remain explicit. Mixed JSON/log
envelopes, in-memory gzip payloads and binary source captures retain their
existing paths. No parent directory is implicitly created by this migration.

`fec086a8ad` replaces twelve adjacent CSV constructor/header/rows blocks
in nine report modules with `write_csv_stream`; `ee47e6abc0` does the same
for three real-time reducer blocks. `856c8f623d` replaces eleven more blocks
in workload, scope and performance reporters. To retain existing TSV and
stdlib-default CRLF files, the same stream writer now accepts `delimiter`
and `lineterminator`, retaining its previous comma/LF defaults. The new
options pass directly to the existing CSV library. Caller-owned streams,
field order, row slices, pagination, partial-file errors, size limits,
temporary-file replacement and numeric calculations stay in place.

| Scope of these four source commits | Result |
| --- | ---: |
| JSON file-write sites sharing the existing implementation | 30 |
| CSV stream-write sites sharing the existing implementation | 26 |
| Distinct production files changed, including the shared helper | 37 |
| Net production source lines | −27 |
| Net test-support source lines | +4 |
| Net source lines, production plus test support | −23 |
| New public test nodes | 0 |

These are this batch's call sites and source deltas, not a repository-wide
duplicate percentage, remaining inventory or coverage count. The maintainer's
seventy-percent duplicated-framework reduction target remains open.
`serialization-source-delta.json` retains per-commit/per-file values; its
27 added CSV calls include one test fixture. The explicit production-only
summary is `serialization-source-summary.json`, which records 26 production
CSV sites and that separate fixture call. Neither record uses a digest.

Dry-run commands precede both host proofs through `make test`, with 24
workers and only the existing measurement module selected. The JSON step
passes **27 items in 2.38 seconds**; after the CSV changes, the module passes
**27 in 2.43 seconds**. The existing private I/O control gains four lines
checking literal TSV/CRLF bytes with quotes, Unicode and an embedded newline.
Existing default-format, row-cap, partial-write and report-reader controls
remain. Logs/JUnit are `json-file-writers*` and `stream-writers-final*` under
`results/test-framework-cleanup-20261119/`. Full-root confirmation remains
with its owner; no unchanged subset was repeated after the final pass.

The actual committed `report` and `ros2-pairs-report` commands also replay
four retained cyclictest cohorts (1102/1129/1323/1403) and two retained ROS 2
cohorts (1341/1406) before and after the real-time writer change. All six
commands succeed in each phase; **all sixteen CSV/JSON files are byte-equal**.
The earlier source is the parent of `ee47e6abc0`, the later source includes
`856c8f623d`; those are source references, not a recovered full runner-checkout
identity. Output folders and command logs remain under `stream-replay/` and
`stream-before-*` / `stream-after-*`; `stream-replay-comparison.json` records
each compared file. Original captures and reference CSVs are untouched.
No plot, guest, trace, sample, unit or image was produced. This validates
retained host reduction and serialization, not a new kernel performance,
admission, publication or correctness result.


Command receipts, November 19 follow-up (`555aa69141`). Four existing scope
reporters now call `tools.common.run_logged` rather than reconstructing their
own command receipts. The callx reporter keeps `rc`; extraction keeps
`returncode`, compressed JSON/stdout/stderr and zero gzip timestamps; class
compilation keeps binary output and its current-time gzip envelope; integer
records keep plain JSON, raw streams and log-before-failure order. The shared
helper API and every invoked tool/argument are unchanged. Production shrinks
eight lines; the existing private I/O fixture grows thirteen, so net source
grows five lines. This is a local sharing change, not a global reduction claim.

One existing measurement node passes in 2.54 seconds after its independent
make dry-run, using 24 workers. Its short child writes NUL/non-UTF-8 bytes and
stderr then exits seven; the control retains raw bytes and the decoded receipt
before raising, and preserves zero gzip headers. Logs/JUnit are
`command-receipts*` in `results/test-framework-cleanup-20261119/`. No new public
node, guest, image/unit rebuild or performance observation belongs to this
cleanup proof. The broader duplication target remains open.


`159595f206` shares five more existing compact CSV writer sites in source
arguments, result-width, helper/call-free retained reports and compiled-call
joins. The existing stream writer receives the same fields and row slices;
LF and the compiled-call TSV delimiter remain explicit/default-equivalent.
Reader logic, counts, compiler calls, failure behavior and caller-owned streams
stay unchanged. This batch is five writer sites with net production source
+1 line including imports, not a source-size reduction or global duplicate
percentage. Existing format/error controls pass as part of the selected
measurement module: 27 items in 2.76 seconds, after an independent make dry-run,
24 workers. Four actual module `--help` commands also return zero. Raw logs and
JUnit use `compact-csv-writers*` and `*-compact-help.log` under the existing
raw folder. No new fixture/public test, guest, image/unit build, performance
sample or definition belongs to this host cleanup proof. The wider duplicated
framework target remains open; active guest profiles are separate work.


Text-mode gzip JSON reads (`3a0131871c`). Seventeen reads in eleven existing
scope/report modules now call the existing `read_packed_json` default branch.
That branch still opens gzip in text mode and invokes `json.load`, retaining
its locale/universal-newline and JSON/error policies. Path objects and the
snapshot's existing string paths remain accepted. Binary reads, CSV/JSONL
streams, explicit parser options, record selection, compilation, verdicts and
write paths are unchanged. Two newly unused imports leave with the migration.
Production source shrinks five lines; test/support source is unchanged and
no helper or public test is added. The standalone compiler-artifact restorer
is outside this report-consumer batch. These are bounded sites/lines, not the
repository-wide duplicated-framework percentage; that goal remains open.

Queue 1595, selected trial 1795106372491694921, runs the existing measurement
module under 24 workers and a 4 GiB limit after the make dry-run. All 27 items
pass in 2.85 seconds. JUnit contains the existing additional subcase records;
it does not imply new public items. The source above identifies this code
change; the host command did not record its complete runner checkout HEAD.
Raw worker log/receipt and `gzip-text-readers*` logs/JUnit are retained. This
host proof adds no kernel guest/image, project compiler build or performance
measurement. Its 27-item module uses installed clang-18 twice for temporary
userspace ELF reader fixtures; the earlier blanket compiler wording was too
broad. These fixtures are separate from the frozen kernel and compiler products.

Initial direct namespace-module help attempts returned zero for five modules
and failed at old flat imports for six. These are retained discovery results,
not six newly restored public commands. The unchanged registry's canonical
`scope-ready` and `scope-saved` help calls both pass; all eleven libraries also
import successfully with their existing flat-library directory on the path.
No main handler, artifact restoration or compiler/guest preparation runs in
those imports. `*-text-json-help.log`, `*-text-json-canonical-help.log` and
`text-json-library-imports.json` retain the exact scopes, including failures.
There is no registry/bootstrap change or new alias in this batch. Passing
host controls and imports do not execute every historical preparation branch.

Retired scope builders (`9045be69c1`, `5fac13f739`, `1c540f11b2`). Tracked
caller review, the current command registry and the handlers' actual code show
five disconnected historical builders: class compilation/loading, header
consumer rebuilding, register-call replay and compiler-variant comparison.
Their original 515 lines are preserved byte-for-byte in the archive; no
archived module is imported or executed. Current configs, inventory/history
references and all raw data remain. The ELF section reader keeps its original
module path and exact function AST for the three report consumers. The only
other live dependency was terminal-authority reporting's borrowed JSON writer;
that same writer now lives with its consumer. Registered commands, report
calculations, frozen compiler/kernel and measurement definitions stay.

In this bounded scope, five active builder modules held 515 lines and now one
11-line reader remains. The terminal writer relocation adds one production
line: net active production -503. Existing host support adds 37 lines, for
net active Python -466 including support. All 515 archived lines still exist;
these figures neither claim a whole-repository reduction nor close the global
seventy-percent framework target. The code map and tool READMEs point to both
the retained APIs and historical source.

Queue 1596 initially fails its one existing host item in 2.62 seconds because
the new synthetic input was plain TSV, whereas the report's later projection
opens a gzip authority table. `5fac13f739` corrects the fixture, with no reader
behavior change. Queue 1597 passes the same item in 2.74 seconds. The complete
changed measurement module then passes all 27 existing items in 2.75 seconds
in queue 1598. Each command had its make dry-run first, 24 workers and a 4 GiB
limit. The metadata scenario keeps incomplete units, bound-object absence and
frozen-list rows explicit; every collector/process launch is intercepted.
No new public test item is added. Source references identify the changes;
these direct host jobs did not record a complete runner checkout HEAD.

The independent archive byte comparison, section-function AST comparison and
four isolated current-library imports also pass. Terminal metadata imports no
retired loader. Raw controls, failed/passing JUnit and queue worker/receipt
records remain under the existing raw folder and queue trials; the companion
`retired-scope-builders-20261119.json` records their exact scope. This proof
does not restore a Source, build a project compiler/kernel product, boot a
guest, create a sample or prove a new definition. The 27-item job1598 module
uses installed clang-18 twice for temporary userspace ELF reader fixtures;
its earlier blanket compiler wording was too broad. The focused one-item
controls do not run those two fixture tests. Full-root confirmation and the separate build-entry
cleanup remain with their owners; final isolation readers stay prepared.

Disconnected contract/launcher follow-up (`fcf1cde57f`, `ffc7dc3d5b`). The same
caller/registry review retires six further historical construction handlers:
C/E preparation, prepared-variant extraction, argument scans, synthetic-fixture
launching, finite-worker supervision and normalization/codegen comparison.
All 598 original lines are preserved byte-for-byte in the archive. Six
saved-data functions retain their original module paths and exact ASTs:
argument reading/summarization, fixture outcomes and finite-batch publication.
The mixed context-inventory and emitted-body report-only/write-tiers paths
remain active. Underlying C fixtures, configs, original evidence, registry,
measurement definitions, kernel/compiler and benchmark settings stay.

This bounded active Python scope changes from 598 to 110 lines, net -488,
with zero test/support additions and zero new public item. Archived source
is retained, so this is neither a whole-tree deletion count nor completion
of the global seventy-percent duplicate-framework goal. The code map and
tool documentation link current readers and archived builders explicitly.

Queue 1599 / trial 1795108062089731380 passes the existing host I/O item in
2.83 seconds after the first three moves. Queue 1600 / trial
1795108225811096498 passes all 27 existing measurement items in 2.82 seconds
after all six moves. Both use 24 workers, a 4 GiB limit and the existing
make-test entry after their independent dry runs. Existing controls exercise
JSON-lines reading and saved-batch publication/format/error behavior; they
do not execute every saved-result branch. Five isolated library imports
also pass. The fixture parser's function AST is unchanged, not a new KVM
fixture observation. Source refs identify these changes; direct host jobs
did not record their full runner checkout HEADs.

The paired byte/AST inspections are retained as
`retired-contract-archive-control.json` and `retained-scope-launcher-control.json` in the existing raw
folder, alongside dry runs, JUnit and the library import record. Full paths,
source scopes and queue trials are in `retired-contract-launchers-20261119.json`.
No archived module is imported, no Source/tool restored, no project compiler
product/kernel unit/kernel image/guest built, and no current image or new
timing sample consumed. The final 27-item module invokes installed clang-18
twice to build temporary userspace ELF reader fixtures, as its existing tests
require; the focused one-item control does not. This is host reader evidence.
Completed host controls need no repetition for this report-only publication.
Central build-entry integration and final isolation readers remain separate
work with their recorded owners and actual future input requirements.

Retired recovery/watch entries (`697b9ba6bd`, `368ac5bd8b`). The WK history
README already records removal of the resume-open-image and hub-checks
commands, and current caller/registry review finds no invocation of their
entry bodies. The 26-line recovery module moves byte-for-byte to the archive.
The hub watch and main functions retain their exact 47/12 source lines in a
71-line archived entry fragment with context/imports; the fragment depends
on its original globals and is not a runnable alias. Every other hub function
(23) retains its AST and module assignments remain equal. Current configured
archive selection, global-body readers, scoped library and saved-report APIs
stay at their existing paths. Performance make references reviewed during
this batch still resolve to existing checks and are preserved.

The bounded active Python scope changes from 587 to 495 lines, net -92,
with no support or public-test addition. Original source/function bodies
remain in the archive; this is not a global framework deletion or completion
percentage. A trailing blank-line warning after entry removal is corrected
in `368ac5bd8b` before the proof, with no function change. Code-map and WK/tool
README links state both current and historical roles.

Queue 1601 / trial 1795108935386146281 passes two existing selected items in
2.95 seconds, 24 workers and a 4 GiB limit, after its independent make dry-run.
These cover metadata/reader contracts and actual configured archive selection
with all build processes mocked; source controls independently compare the
23 retained functions, module assignments, entry function text and archived
recovery bytes. No new test node or support assertion is added. Source ref
`368ac5bd8b` identifies the change, not a recovered full runner checkout HEAD.
The exact selection, source lengths and raw paths are in
`retired-hub-entries-20261119.json`.

Neither archived entry is imported or run; no old recovery, watcher, source
restoration, compiler/kernel/unit/image product build, guest or current image
read occurs. The two-item selection omits the temporary ELF compiler tests
present in the full 27-item module. This is host interface evidence and
source compatibility, not new kernel execution, performance or definition
proof. Frozen inputs, measurement definitions/settings, paper/story/design
and all raw stay. The wider cleanup and final image-dependent work remain
open with their existing owners; green controls need no report-only replay.

Shared build-entry cleanup (2026-11-19, maintainer reassignment at 17:38).
The active pipeline previously started a make for each requested stage, and
retained readers recursively started the same make graph. The canonical
pipeline now invokes one orchestration make for the requested goals, using
ordinary prerequisite edges. Kbuild, unit lowering and measurement-helper
submakes remain parallel producers. The old 46-line stage loop is archived
byte-for-byte; its executable path delegates to the canonical entry. Marker
waiting is a prerequisite, and the existing profiler owns append-only stage,
failure, CPU and memory records. Explicit rung/jobs options become make
arguments; existing environment defaults remain accepted. The AOT link/relink
argument vector is constructed once. No compiler lowering or kernel changes.

Before the first source change, 01-minimal image/census/live make previews
were saved (3/56/77 lines, all return codes zero). Afterward they return zero
with 75/49/75 lines. These raw logs are not byte-identical: census removes
three recursive tree dispatches and duplicate BTF extraction; live removes
redundant unit extract/all calls. The units graph already owns extraction.
The original image preview only printed a shell wrapper. A supplemental
expansion of historical config/boot source, read through git on stdin after
the edit, differs from the new image graph only by those unit calls and the
new wait/finalization commands. Remaining leaf command lines and order match.
Generated index/stage includes are marked old in every recursive dry make;
actual builds still refresh them normally. The four existing image/ELF files,
configuration and generated index/stages retain their sizes and timestamps.
This disk state is mixed, and supplies no matched performance pair.

Queue 1605's first attempt ends with an incomplete report after a thread-start
error during teardown; it establishes no OOM attribution. Queue 1606 exposes
the retained test fixture's missing compilation catalog (one failed, two
passed in 7.63 seconds). With that catalog supplied, 1607 passes three items
in 13.07 seconds. After direct option forwarding, 1608 passes those three
existing host items in 11.12 seconds, eight workers and an 8 GiB bound, dry-run
first. Real toy make graphs check one entry for multiple goals, ordered stages,
failure/retry log retention, marker waiting and retained-corpus preparation;
producer processes in the new scenarios are intercepted. The existing node
also runs installed-clang C/assembly/LLVM fixtures, the real extractor and
shared SDK incremental target lookup/install through CMake/Ninja. Earlier
blanket no-compiler-build wording was too broad; SDK rebuild activity was
not separately recorded. No real Linux kernel unit/image build, KVM execution,
new public item or measurement occurs. Source refs identify changes; the host
jobs did not record their entire runner HEAD.

The thirteen-file production scope grows from 2,029 to 2,102 lines, including
the existing profiler, compatibility path and six unchanged registered shell
interfaces. Test support grows by 37 lines. This removes duplicate orchestration
and link command construction, not overall source volume; the global reduction
target remains open. units.mk's bounded parallel dispatch and registered shell
contracts stay. Exact per-file counts, commands, retained failures, intentional
diffs and limits are in build-entry-cleanup-20261119.json and the shared tree's
raw/build-entry-cleanup-20261119. Current graph/control work is complete;
configuration producers and final measurements remain with their named workstreams.

Mixed retained-reader follow-up (November 19). The entry's retained-input
selection required every requested goal to be a retained alias. Combining
`sync` and `verified-package` therefore restored the Source producer edge.
Historical jobs 151/155/158 used the analogous controls-plus-census form;
those old runs do not establish a new execution of this regression. Test
`e2940fdb20` extends the existing make/retained-input node, and queue1612
reproduces the unexpected dependency on a Native boot image in 7.71 seconds.
All producer processes in the new retained-reader scenarios are intercepted;
the failing assertion precedes the later existing compiler/extractor fixtures.

`f55ef4e0c7` retains compiled-input mode when retained readers are combined
with helpers; explicitly requested normal Source stages still select the
normal producer graph. This replaces the request classification, adds no
acceptance gate and changes no compiler/kernel implementation or measurement
definition. The first confirmation, queue1613, passes the mixed-reader case
but fails the new Source expectation: that fixture marks every producer
input old, so make correctly did no work. `d4515a5744` forces the intercepted
fixture graph to need work. Queue1614 then passes the existing item in
11.46 seconds, eight workers and 8 GiB, dry-run first. It proves that helpers
do not invoke Source and that a normal Source stage invokes its producer
once when work is required. No public item is added. All three worker/JUnit
records remain, including the 7.58-second fixture failure in1613. Direct
host jobs identify source references, not a captured complete runner HEAD.

| Host queue | Result | Interpretation |
| --- | --- | --- |
| 1612 | Expected failure, 7.71 s | Mixed reader reaches an unintended Native-image dependency |
| 1613 | Failure, 7.58 s | New Source fixture incorrectly expects work from inputs all marked old |
| 1614 | One item passes, 11.46 s | Mixed reader reuses inputs; explicitly stale Source fixture invokes one producer |

The successful existing node also compiles temporary C/assembly/LLVM fixtures,
runs the real extractor, and requests shared SDK incremental target checks
and installation. It does not rebuild a Linux kernel/image or lower a real
kernel unit corpus. SDK rebuild activity is not separately recorded; do not
turn the mocked new scenarios into a blanket no-compiler claim for the node.

Fresh pre-edit 01-minimal image/census/live previews and their post-edit
counterparts all return zero and match byte-for-byte (75/49/75 lines).
The mixed-reader preview intentionally changes from 48 to 31 lines, removing
unrequested Native/tool/feature/units work; retained packaging commands stay.
Generated includes are frozen only during dry-run. All four image/ELF files,
configuration and generated index/stages retain their sizes and timestamps.
Production adds one line and existing test support adds thirteen. The entry
batch totals therefore become 2,029 -> 2,103 production lines, with fifty
support lines added; global reduction remains open. Exact scope, controls,
failure distinctions and command diffs are in
`retained-mixed-entry-20261119.json` and shared-tree
`raw/retained-mixed-entry-20261119/`. No real Linux kernel unit/image build, guest,
new measurement, benchmark-setting or paper/story/design change occurs.
