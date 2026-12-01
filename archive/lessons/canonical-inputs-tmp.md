# Canonical inputs disappeared from /tmp

The [November3 runtime composition](../../experiments/aot/runtime-rungs/retained-components/analysis.md#retain-completed-component-results-across-interruption-2026-11-03)
retains emitted objects in the workspace, but loses its worker and scratch
before the final entry plan is written. No terminal receipt means no complete
compiler run or runtime success may be inferred. The shared source-component
compiler now atomically retains each completed component's entry records and
actual backend exception beside its objects. Explicit unchanged-run resume
reuses those records; missing objects recompile, and incomplete components
have no completion receipt. Existing host and matching Native1 KVM controls
pass, including actual compiled execution after reuse. This repairs recovery;
full runtime publication and restoration remain pending.

After the October30 workspace volume recovery, STORAGE's uncommitted
[storage results CSV](../../experiments/p-compiler/storage-symbols/results.csv)
contained a zero-filled record while its surviving surrounding rows remained
readable. The damaged bytes are retained under
`results/storage-symbols/damaged-csv-post-crash.bin`; the lost record supplies
no experiment outcome. The CSV preserves an explicit damaged-record entry,
and the anonymous-pool KVM control was rerun into a fresh raw directory.
Running jobs and empty crash-time logs are not completed results. The
[storage report](../../experiments/p-compiler/storage-symbols/analysis.md)
distinguishes the surviving evidence from the interrupted work.

The [October 30 MEASURE native preparation](../../experiments/measure/ladder/analysis.md)
retains working native ELFs and boot images, but their saved full-LTO modules
produce source-inventory headers without C-body rows. The completed full
native image passes BusyBox and virtio KVM comparisons. Native ELF definition
inventories and denominators remain available from concrete C DWARF records;
complete original-source capture remains an IMAGE issue. The separately
supplied minimal source module does contain C bodies. Raw decoded captures
remain in `results/measure-native-source-scope-20261030/`, with the native
execution record in `results/measure-full-native-kvm-20261030/` and verdicts
in the [workstream CSV](../../experiments/measure/ladder/runs.csv). Missing source
records supply no compiler or verifier verdict; compilation stays unknown.

The October 31 [IMAGE compiler handoff](../../experiments/aot/a3d/rung1/compiler-snapshot/analysis.md)
repeats the cross-filesystem trap with an executable: a byte-only fallback
copy preserves its hash but loses execute permission. Candidate tests used
the node build and missed the broken workspace copy. The existing shared
pin helper now preserves metadata on its copy path; its forced-cross-device
unit executes the copy after producer retirement, and the real KVM regression
uses the retained workspace backend. Missing execute permission is a host
preparation failure, not a native-function verdict.

The October 29 A2 build captures its pre-objtool native object under
`/workspaces` for later image links. Its first attempt used a rename from
`/var/tmp` and failed with `EXDEV`: those paths are different filesystems.
Copy the input while keeping the original Kbuild output in place. The failed
link is retained in `results/aotlink-a2/ref-native-build-v2.log`; this setup
failure receives no boot or verifier credit.

The FORMAL in-place suite also found the retired
`.build/wk-link-image/image/vmlinux` still named by the compiler case catalog.
BTF readers failed with ENOENT; those are missing-input failures, not compiler
admission verdicts. The catalog now uses the present full development image.
The stock-helper reader needs more than BTF: its sibling `helpers.o` must be
LLVM IR from the selected original source, while the native development build
holds an ELF object there. Its explicit retained fixture therefore contains
BTF from the development image and helper IR compiled with that build's saved
command plus `-emit-llvm`; the command is recorded in
`archive/experiments/formal-f1/compiler-input-config.json`. No helper matcher or source
body was weakened. The original failed suite and affected-case retries are
retained under `results/formal-inplace-bounds/`. Passed unaffected cases were
not replayed, and the fixture recovery is not a native execution claim.


The [October28 native C record-result replay/CSVs](../archive/experiments/p-native-record-20261028/analysis.md)
also encounters a retired, previously published raw selection table when
starting its second full comparison. That setup failure supplies no compiler
verdict. The exact selection had already been copied into the experiment's
config files; use that copy, the byte-identical retained BTF image, and the
first comparison's copied baseline artifacts. Compiler binaries and native
inline inputs are retained separately under `/workspaces/ebpfos-p-inputs/`.
Retiring published raw output must not retire a later experiment's inputs.

The [October25 binding regression control](../experiments/p-asm-files/binding-regression-20261025/analysis.md) finds that retained compiler objects and units can themselves be symlinks into another run. Default tar creation preserved those links rather than their bytes. Before deleting step scratch, archive resolved regular files and compare every archive member with its input: this replay retains 200 objects, 200 units and four metadata files, with zero symlink members. Its 177/200 KVM result is unchanged by the archive correction.

The [October19 adjusted-view replay](../../experiments/v-verifier/TYPE-CLOSURE-REFRESH-20261019.md)
names the retired `.build/kernel-x86_64/arch/x86/boot/bzImage` in its historical
command. Compilation completes but image hashing fails before KVM. The runner
now checks image/BTF existence before compilation; the retry explicitly records
the borrowed image. Original canonical stock admission succeeds but its test-run
returns errno524, so only the separate completed retry supplies execution
credit. Preserve both failed preparation and failed execution, rather than
silently substituting an image in the old result.

SCH's [remaining-file run/CSVs](../archive/experiments/sch-file-link/rest-20261016/analysis.md)
loses WK062409's loose typed units and compiler build during its file loop.
The initial syscalls.c reader stops without a compiler verdict. Reading the
same run's retained module/admitted source archives by function and ID
restores234 checked original inputs byte for byte; two exact compiler
binaries come from the experiment cache. No canonical IR/BTF/image is copied.
The file runner records a truly absent input and continues unaffected roots,
rather than substituting another run or dropping its denominator. The original
failure, source readback and tool recovery remain under
`results/sch-rest-20261016-01/`; this recovery is not new execution evidence.

The [P boundary screen/CSVs](../../experiments/p-asm-files/native-boundary-screen-20261015.md)
first borrows15 WK source-unit paths already retired by their producer. Those
missing-input results receive no ABI verdict. Extract the selected63 bodies
from the completed prepared module instead; raw assembly is a different phase
and lacks its lowered variadic records. Both attempts remain in
`results/p-native-boundary-screen-20261015/screen.tar.gz`; no whole-image copy.

SC's [writer follow-up/CSV](../archive/experiments/sc-static-calls/WRITE-LEDGER-PRIORITY-20261014.md)
also loses the completed `144219Z/assembly.bc` path before its scoped index
reader opens it (exit 2). The separate canonical fallback finds zero candidate
stores among 3,972 present names, with 127 absent; it is not an exact-input
comparison. The interrupted alias reader produces no result. Commands and
both outcomes remain compressed in `results/sc-write-ledger-followup-20261014/`.
Published derivatives need an open descriptor through their consumers;
the durable canonical cohort cannot silently replace one that retired.

The [SC native-prototype check/CSV](../archive/experiments/sc-static-calls/NATIVE-PROTOTYPES-20261013.md)
reads nineteen APIC calls successfully before WK retires its prepared module.
The later baseline reader returns 2 because that path is gone; the candidate
result is retained as unpaired evidence. The two-body comparison instead holds
P's separate retained source unit open through both readers, with the same
input hash before and after, without copying IR. Raw:
`results/sc-native-prototype-20261013/`. No APIC before/after or KVM gain is
inferred from the missing baseline.

Canonical compiler and execution inputs cannot depend on temporary storage that disappears during a Workspace restart or cleanup.

The [P SGDT check/CSV](../../experiments/p-asm-files/sgdt-20261012.md) encountered
retirement of WK `115821Z`'s table and prepared module, then read the new
`163930Z/bindings.bc` while its producer still held an empty output. Selection
returned zero definitions; the expected four-function check rejected that
diagnostic. The completed prepared input is held through an inherited open
descriptor while the scoped extractor reads it, without copying the module.
The before/after arms use the same extracted units from the new cohort; they
are not compared numerically with the retired cohort. Raw
`results/p-sgdt-20261012/` preserves extraction logs and the cohort record.

## What happened

The October 13 [proc-directory prototype](../experiments/proto/archive/loops/proc-subdir-verified-steps/analysis.md)
loses access to WK's published `212637Z` archive between attempts. The third
attempt stops in host selection before compilation or KVM. Its earlier
attempt had already retained the selected function's flags/cause, the six-event
BusyBox caller row and checked two-edge caller path in `selection.json.gz`.
The final attempt reuses that small captured selection and the durable
canonical leaf/image, without changing the measurement cohort or copying the
whole module. Raw `results/proto-proc-subdir-20261013-03/` and `-04/` retain
the setup failure and completed execution. Published-raw retirement can be
compatible with scoped continuation when the exact derived inputs are retained;
it must not silently substitute a new cohort for the missing selection.
The subsequent [paired-bitmap prototype](../experiments/proto/archive/loops/bitmap-and-verified-steps/analysis.md)
locates that same completed table inside `results/wk-history.tar.gz`, member
`wk-history/wk-20261012T212637Z.tar.gz`, and reads it without unpacking.
The previous path was retired; the numeric records were compacted rather
than lost. Both guests pass with the same selected cohort and durable pins.

The [bounded-length prototype](../experiments/proto/archive/loops/strnlen-verified-steps/analysis.md)
also encounters a compacted table schema in WK `025513Z`: the archived
per-function row retains `failure_cause` and `own_body_verdict`, rather than
the live row's `verifier_class`. Its first report stops with a missing field;
reading the retained normalized cause repairs the report without changing
the cohort or any execution. Compact archives preserve the relevant facts,
but consumers must use their recorded fields rather than assume the live
table's schema. Saved selected objects also allow an interrupted compiled
guest to resume after native completion, without rebuilding the source.


The 2026-10-03 [pre-cut round record](../history/m2-busybox-set-rounds-before-closure-cut.md) says `677feac1` stopped after 800 compiler cases and before KVM when `/tmp` inputs vanished; two rebuilds differed from the manifest. [The 999-cohort archive](../history/m2-busybox-set-999-cohort.md) preserves the surviving exact image and missing original linked IR. [Two-pipeline recipes](../history/m2-busybox-two-pipeline-recipes.md) separately record an earlier raw trace lost on restart. Later pins live under `/workspaces/canonical/`.

The October 4 e35a684a conditional fault-load report had completed all 999 compilation rows but only 200 of the 261 object loads: 68 admitted in those two four-vCPU KVM batches. Its exact matching image and linked IR were deleted from `/tmp/p-atomicxor8-20261003/` before the final 61 loads; available images had different hashes, so the full verifier total remained unknown. The later 0679b774 report records recovery of the exact image and completion of the remaining batch, leaving both sides at 261 compiled/94 admitted. One split console PASS was retried alone and admitted with `LOAD_RESULT 0`. Raw: `results/u-sections-20261003/canonical-conditional/`, including `guests/4/guest.log`. This review did not repeat those loads. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

At 05:27 UTC on October 4, [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md) records another consumer interruption: V started its corrected full run with the committed machine pass, but shared /tmp/p-atomicxor8-20261003/ IR and image disappeared before the splitter could read the IR. results/v-native-initializer-999-20261003/inventory.log records failed setup, with no guest result. The six standard dead-entry retry admissions were not rerun for that rule. The last completed combined count stayed 260 BPF objects/101 stock admissions and four previously measured composed functions; those counts did not measure this interrupted attempt.

The 2026-10-10 assembly handoff exposed the same lifetime error in a census:
WK `110731` referenced 66 objects under the removed `.build/u-endstate-kernel`.
Only 3 of 120 bodies lifted. The generic MC rule now reads their exact linked
image extents with the existing section decoder: 11 definitions, 47 aliases,
62 explicit requirements; five of eight restored bodies pass scoped stock
KVM. Corrupt objects and missing images remain failures, and unsized recovery
ranges are not guessed. [Analysis/CSV](../../experiments/p-asm-files/BATCH.md)
cite `results/p-live-assembly-20261010.tar.gz`, baseline/candidate reports,
`scoped/summary.json` and 1,024 separately executed CFG-family comparisons.

## Root cause

The [SC readback/CSV for WK `111520`](../archive/experiments/sc-static-calls/WK-READBACK-111520-20261011.md)
records a recurrence on 2026-10-11: WK `114649` requested the retired
`results/p-string-ports-20261010.tar.gz` and stopped in preparation, before
any new admission result (`batch-failure.json.gz`). The source objects now
have a durable canonical archive; the unchanged earlier call-binding artifact
and completed replay remain separate from the interrupted new attempt.
Retiring published raw evidence does not retire an active compiler input.

Inference: disposable directories were treated as durable experiment inputs. Rebuilding could produce a different configured artifact and could not recover the exact old measurement.

The incomplete report directly identifies deletion of the exact image and IR before the consumer finished; it does not establish who deleted them or why. A different available image could not supply the outstanding same-image result. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

The report identifies disappearance before source splitting, rather than a compiler-rule or verifier rejection. It supplies no cleanup command, responsible process or successful matching rerun in that checkpoint. Inference: another workstream consuming the same temporary pin made its lifetime a shared dependency. [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md).

## Options and trade-offs

Temporary files are cheap and appropriate for disposable derived IR. Copying all canonical assets into every result would resist one deletion but fills shared disk. One durable canonical pin with compact manifests and compressed outputs minimizes space while allowing exact stock and native comparison. Rebuilding is useful for a new baseline, not a retroactive old result. This infrastructure supports P4/P9 without runtime cost.

Keeping one durable canonical input in place prevents this dependency loss without per-run copies. Recovering the identical image allowed the historical remaining loads to finish; loading a different image would create a new baseline. Retaining only the partial table is honest when recovery is impossible, but it leaves the full metric unknown. Storage and orchestration effort protect source/configuration comparability under unchanged stock checks; no runtime speed or compiled Linux execution follows from completing synthetic load probes. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

Continuing with another image or rebuilding different IR could provide a new diagnostic but would lose the old comparison. A durable canonical pin reused in place protects fidelity and unchanged-stock comparability at storage-management effort; per-run copies would waste the shared disk. Retaining the failed setup and the last completed metric costs little and prevents promotion of an unexecuted rule. Neither this interruption nor its reporting establishes Linux execution or runtime performance. [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md); [current input policy](../../docs/implementation.md).

## Decision and rule location

[Implementation disk/input policy](../../docs/implementation.md) forbids canonical copies; WK protocol reads persistent pins and stores derived results compressed.

The earlier report withheld its full count; the later report separately recorded recovery and completed loads. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns shared inputs and honest execution evidence, and [Design Measurement](../../docs/design.md) owns matching-source comparisons. The observed interruption was resolved in this run, without retroactively describing the partial snapshot as complete. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

The checkpoint retained its setup failure, stated that the six retry cases were not rerun and kept the prior completed baseline separate. [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md). [CONTRIBUTING.md](../../CONTRIBUTING.md) requires actual execution evidence; [Implementation](../../docs/implementation.md) owns persistent shared inputs without canonical copies. This checkpoint does not establish recovery of the missing old IR.

## Notice it early

Check durability of original IR, BTF, image and trace before a long run. If an exact input is lost, preserve partial evidence and withhold comparable rerun claims.

Track the last consumer of an image and IR before retiring temporary storage. When a batch loses an input, retain its exact completed rows and the pending denominator; complete the old comparison only with the recovered input. [Incomplete whole report](https://github.com/eunomia-bpf/ebpfos/blob/e35a684a/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md), [completed whole report](https://github.com/eunomia-bpf/ebpfos/blob/0679b774/archive/experiments/u-imports/SECTION-CONVENTIONS-CONDITIONAL-FAULT-LOAD.md).

Check that the exact shared pin survives through every dependent splitter, compiler and guest consumer. A setup log ending before IR read must remain a preparation failure, even if earlier runs already published admission counts. [the whole October 4 V checkpoint](https://github.com/eunomia-bpf/ebpfos/blob/b320bebdbed3a90b1c17bffca1c45127127d3ceb/experiments/v-verifier/STATUS.md).

## Related lessons

[changed vmlinux](changed-vmlinux.md), [disk pressure](../../docs/dev/lessons/disk-pressure.md), [measurement identity drift](measurement-identity-drift.md).

## Prepared-input retirement during a scoped check, 2026-10-11

The October 12 [NUL-terminated case-comparison prototype](../../experiments/proto/archive/loops/strcasecmp-verified-steps/analysis.md)
also found WK `235356`'s prepared module absent before its first extraction.
`llvm-extract` returns 1 with `No such file or directory`; no compilation or
guest runs from that input. The subsequent scoped extraction reads the
durable canonical original at
`/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc` in place, selecting
only `strcasecmp` and its `_ctype` initializer. That input is explicitly
different from the removed prepared module; the new unsplit/cut comparison
does not restore or measure WK's old pipeline. Raw
`results/proto-strcasecmp-verified-steps-20261012-01/source-extraction.log.gz`
retains the failed read, and the next attempt records its actual input.

The [SC selected-area check and CSV](../archive/experiments/sc-static-calls/SELECTED-AREA-EFFECTS-20261011.md)
read WK `115921`'s six prepared bodies in place and retained paired JSON and
their printed bodies. WK completed and pruned the full prepared IR while the
compiler suites were running. The final query, after a metadata-only reader
repair, returned exit 2 before reading any function. Its earlier pair remains
evidence for the source-span rule; it cannot stand in for an executed final
prepared-input query. The final controls and canonical six-body check are
separate scopes. No whole-image rebuild or input copy was launched to fill
the gap. Raw `final3-candidate-status.json`, input hashes and query results
remain in `results/sc-core-atomic-effects-20261011.tar.gz`.

The October 12 [descriptor-path check/CSV](../archive/experiments/sc-static-calls/NULL-POINTER-PATHS-20261012.md)
also lost a WK hub's prepared path before both readers opened it (exit 2).
The completed pair uses the retained `image/bindings` cache receipt, verifies
the decompressed content hash and reads the leased blob into stdin without
copying IR. It verifies only eleven named bodies. The failed file reads are
setup failures, separate from the identical completed analysis; reconstructing
the whole image was unnecessary. Commands and receipts remain in
`results/sc-null-pointer-paths-20261012T042833Z.tar.gz`.

The [October 12 DF extraction repair and CSV](../../experiments/p-asm-files/df-extraction-20261012.md)
recurs on smaller dependencies: WK completed `032234` and retired its catalog
and unit tool between host checks. The next MC pass aborted at a missing
catalog after descriptor binding, and extraction could not start its tool.
The corrected diagnostic retains the small catalog and executable from
`082200`, records their hashes, and reads canonical IR/BTF/images in place.
Its scoped pair uses that run's recorded recipe and non-P plugins, separately
from the older completed run. These are setup failures, not assembly or
verifier rejections; raw `results/p-df-extraction-20261012/` retains them.

## Retired private source before its next build, 2026-10-12

The [RDPMC family/CSV](../../experiments/p-asm-files/rdpmc-20261012.md)
first stops on missing `scripts/pahole-version.sh` and `scripts/Makefile.btf`:
WK had retired matching files from P's inactive private source after LGDT.
`retired-source-native-build.log` preserves the failed preparation, with no
KVM. Restore missing paths from the cleanup's recorded `ab9e14528` commit,
preserve every existing private path, and reuse original checkout timestamps
only where restored bytes match. The source restoration records distinguish
that same-content repair from instruction overlays. The operator interrupts the
next build before completion; no fresh image or KVM is claimed. No
canonical IR, BTF or image is copied. Retire the restored matching files after
the family's analysis/CSV is pushed, preserving private edits and ready images.

The [October 14 hardware bulk/CSVs](../../experiments/p-asm-files/native-hardware-bulk-20261014.md)
recurs on a private header and a retired executable. The minimal L1 source tree
has no FPU `legacy.h`; the recorded old `pahole` path disappears before final
BTF generation. These are setup failures, not compiler/verifier rejection.
Use the original header from the retained configured source and the existing
v1.31 executable, then resume the same own partial image at its failed link
stage. One subsequent registration boot succeeds; no canonical asset is copied.
Both failed reads and resumed commands remain in
`results/p-native-hardware-bulk-20261014/`.

## Recover selected runtime inputs from recent retained work, October 13

The [registered owned-data integration](../archive/experiments/rt-component-runtime/registered-storage-analysis.md)
stops before KVM when shared cleanup removes its old frozen compiler pilot and
outer archive. Recent published RT work archives still contain that same compiler
and the selected original providers, native objects, named bitcode, BTF contracts
and workload. The runner reads only those small members in place and exposes
compiler/component run options; it does not reconstruct the full image or copy
canonical inputs. Compiler records remain unchanged, and provider bytes match
the recent archive. Both separate native/eBPF KVM and allocator regression pass.
The failed preparation remains in `results/rt-registered-storage-20261013-01/`.

Retained selected artifacts can recover a scoped experiment after its original
pilot root is deleted; they do not replace the durable canonical image inputs
needed by WK. Record the actual archive used and preserve the unexecuted attempt
as preparation failure rather than verifier rejection.

The [accounting-runtime replacement regression](../archive/experiments/rt-component-runtime/reference-handover-analysis.md)
finds the entry-set runner still naming that deleted compiler/source pilot. It
now uses the same selected recent work members, with compiler/component run
options and the runner's original 128-request workload contract. Both separate
KVM modes pass; all twenty-nine preceding allocator/runtime lifecycle streams
remain byte-identical. Selected contracts and original providers recover this
scoped regression without rebuilding or copying the canonical image.

## Retired WK time unit, 2026-10-13

The [time-component failed-load test/CSVs](../archive/experiments/rt-component-runtime/time-load-failure-analysis.md)
completes its separate native/eBPF pair, then its first preceding-arrival
regression stops before compilation because WK's `184705Z/units/6180.bc.gz`
has disappeared. Raw `results/rt-time-load-failure-arrivals-regression-20261013-01/`
retains the host traceback; neither guest starts. The runner now defaults to
the preceding RT run's compressed selected `source.bc.gz`. Its decompressed
11,404 bytes equal the captured WK input exactly; the completed regression
retains the same source, native extracted function, executable sections and
full histories. No new cohort or canonical copy is substituted. Raw successful
runs are `results/rt-time-load-failure-20261013-01/` and
`results/rt-time-load-failure-arrivals-regression-20261013-02/`.

## Retired static library during exec-runtime preparation, 2026-10-14

The [complete exec-input migration test/CSVs](../archive/experiments/rt-component-runtime/binprm-arrivals-analysis.md)
finds the time runner still naming the retired
`.build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
Three host preparations stop during C++ linking, before KVM; raw
`results/rt-binprm-arrivals-20261014-01/`,
`results/rt-binprm-arrivals-regression-20261014-01/` and
`results/rt-binprm-arrivals-wheel-regression-20261014-01/` retain the failures.
The runner now defaults to the selected image's static library and records
its resolved path and hash. The actual current library is a new input, not
an asserted recovery of the deleted archive. Six separate native/eBPF guests
pass; both preceding regressions preserve complete histories and all five
component/runtime executable sections. Canonical inputs are reused in place.
Failed private work is byte-verified in compressed archives before retirement
after the analysis and CSVs are pushed.

The [SC known-caller check/CSV](../archive/experiments/sc-static-calls/PUBLIC-EFFECT-GUARDS-20261014.md)
completes both 431-body source queries before WK retires its derivative IR.
A later evidence-preparation hash read fails with `FileNotFoundError`; the
initial readback and both completed outputs are retained in compressed raw.
Record derivative readback before starting dependent work; a published owner
may retire its old intermediates while another workstream is preparing evidence.
No replacement source, canonical copy, KVM run or admission gain is inferred.
Raw: `results/sc-public-effect-guards-20261014/`.

## Exact prepared-blob recovery, 2026-10-14

The [SC initializer replay/CSV](../archive/experiments/sc-static-calls/UNIT-INITIALIZER-WITNESSES-20261014.md) loses WK's prepared derivative during a compiler build. Its saved P9 preparation record identifies blob `deb0f0956fe90c993a8dffd69773816123aeb74997de798709e376d429b18ce0`; reading that exact blob into a leased memory file descriptor permits the six-body replay without rebuilding or copying canonical inputs. Five unchanged native inputs reproduce their recorded hashes. Pin the derivative before dependent builds; record recovery identities rather than substituting current preparation. Raw `prepared-recovery.json` and extraction receipts are in `results/sc-unit-initializer-witnesses-20261014/scoped-evidence.tar.gz`.

The [SC live-argument check/CSV](../archive/experiments/sc-static-calls/LIVE-ARGUMENT-IDENTITIES-20261014.md)
finds WK `181433Z/native.bc` retired before its readers start. Both final arms
instead lease the durable canonical original in place and record that different
IR stage. The preceding prepared-IR report's 14 calls become 13 at this source
stage; they are separate cohorts. No missing prepared input is reconstructed or
counted as a compiler/verifier failure. Raw input receipts and completed queries:
`results/sc-live-argument-identities-20261014/evidence.tar.gz`.

## Retired historical runtime reports, 2026-10-14

The [actual allocator entry/CSVs](../archive/experiments/rt-component-runtime/native-entry/allocator-analysis.md)
finishes its fresh candidate-cleanup KVM pair, then its report chain fails on
`rt-native-entry-rseq-regression-20261014-01/native/verdict.csv.gz`: that
already-published historical raw directory has retired. The report now accepts
explicit saved regression tables; the multi-component report uses its committed
`multi-data/primary-regression-*.csv`. New execution checks still read the new
guests' raw outputs. The main 181-check extraction is byte-identical before and
after this change; the fresh regression passes 161. The 119 filesystem and 130
rseq checks are reused committed extracts, not fresh execution or fresh raw
re-extraction. The missing-file traceback stays with the fresh raw run. No
canonical source/image is copied or substituted, and no KVM repeat is needed
for this reporting correction.

The [October 15 dispatch PoC/CSV](../archive/experiments/sc-static-calls/CHECKED-DISPATCH-20261015.md)
finds WK's retired `003254Z/assembly.bc` absent (tool exit 2). The durable
canonical IR remains available and is borrowed for the scoped retry, hash
`d391012a6ba4`. This changes the preparation cohort; the result is source
lowering feedback, not a paired admission delta.

The [October15 queued-image lifetime repair/CSV](../history/wk-runs/wk-followup-image-link-20261015.md) finds that linking a follow-up through the predecessor’s build-image alias makes later predecessor cleanup break a live input. The host launch fixture reproduces the dangling link after removal; resolving the existing provider before linking passes all five follow-up controls. Actual readback retains the unchanged2ce9c4a2248f image hash. No canonical input is copied. After publication, only the waiting observer is reloaded; compilers/KVM guests remain active. The actual next image remains readable with its unchanged hash after old parent/controller removal. Compressed failed/passing controls, source and actual reload/retirement receipts are under results/wk-sched-compiler-refresh-20261015T123955Z/image-link-recovery-20261015/.


The October16 [retained scheduler boundary check/CSVs](../experiments/p-asm-files/native-retained-init-20261016/analysis.md) borrows WK110548’s prepared IR in place for one named two-function extraction. WK completes and retires its tree before P’s final identity audit, which stops on the missing file. The extracted units, their names, exact hashes and completed strict imports survive; no missing full prepared-IR hash is invented. Hash a borrowed intermediate while the reader still owns it and retain only the selected derivative needed for the check. Committed WK identities still describe that run; P claims no new whole-image or source admission. Raw `results/p-retained-init-code-20261016/`.


## PP borrowed aggregate retirement, 2026-10-16

The [field-policy check/CSVs](../archive/experiments/pp-process-versions/field-analysis.md)
loses P's borrowed callback-bulk native aggregate during image preparation.
The missing-input command stops before image linking or KVM. Recovery uses
P's surviving published aggregate and retains one compressed copy of that
actual input for this run, together with its original prototype additions
and complete catalog. Pairing a newer aggregate with old metadata is not
identity-preserving: the first resulting registry refuses, and a separate
corrected KVM pair is required. Keep both failures distinct from the final
execution claim. Raw preparations: `results/pp-field-image-20261016-01/`
through `-03/`.


The [October16 whole-image input-loss readback/CSV](../history/wk-runs/wk-full-input-loss-20261016.md) records a borrowed active P packet-class image disappearing during load preparation. The whole-image watcher retains17739 compiled originals/427 auxiliaries and ready compressed loads,but stops before production verification because vmlinux ed05559246d73a and bzImage b2893972db36 are absent. Resume must restore those exact originals:compiled kfunc IDs,prototypes and addresses cannot transfer to another image. Keep an active reader's canonical inputs until it finishes,even when the producer has pushed its own step;do not satisfy a disk-retention target by deleting them. Existing failure/resume handling preserves the interrupted cohort;no extra gate or identity scheme is added. Surviving source IR and a different producer ELF do not establish restoration.


Final SC-to-P handoff (2026-10-17): a fresh hash readback finds 17 of 28 retained handoff records intact and 11 paths missing, including the older `.build/sc-catalog-current-20261016/` inputs and the refresh tree’s borrowed `native_inline.o` symlink target. Historical successful pin checks do not establish present availability. The [per-record readback](../archive/experiments/sc-static-calls/FINAL-HANDOFF-20261017-pins.csv) records expected hashes, surviving hashes and missing paths; the successor must use current coherent inputs or recover exact archived bytes before reuse. No deleted-input rerun is claimed.


The [October17 repeated active-image loss/readback](../history/wk-runs/wk-durable-inputs-20261017/analysis.md) interrupts both the full015712 watcher and scheduler014628 during compile-cache rechecking after their borrowed P formatter ELF disappears. Keep this host interruption separate from verifier rejection. Recovery uses retained matching aeda image/catalog bytes, moved by same-filesystem rename into durable canonical storage with old-path symlinks and unchanged hashes/inodes; no canonical asset is copied. Preserve the distinct runtime8fea image in the same way. The unavailable e77 cohort receives no transferred verdicts, and the retained aeda scheduler baseline permits a comparable fresh compiler refresh.


The [current352 entry-observation setup/builds](../history/wk-runs/wk-linked352-20261017T023757Z/analysis.md) shows that a retained RT handoff no longer has the older `canonical-triples/` or `controller-build-inputs.zip` layout. Consume its actual manifest paths or offered-triple archive and the retained image-input authority header;the EV39 executed-tools foundation supplies the same loader objects (its libbpf bytes match the RT reader archive). Allfive host builds pass before any execution credit. An old directory recipe alone does not establish missing compiled bodies or justify regenerating/copying canonical images.


The [live-delivery preparation](../experiments/eval/agent-evolution/task-agent-transport/preparation.md) found a transitive retirement dependency: the preceding live result reader reopened the older call-cost prepared archive even though the exact default-control capsule was already stored in its own raw. Comparing that local capsule with its actual guest inputs and the retained minimal foundation removes the duplicate full-raw dependency; all40 existing result CSVs remain byte-identical. The raw `results/wk-task-agent-transport-20261017T135240Z/reader-input-dependency.json.gz` records the inspected paths and readback. Before retiring an older result, inspect readers as well as active process arguments; pushed tables alone do not reveal a later reader opening a redundant old archive.


RT's [Batch28 arrival-history repair](../../experiments/rt-live/image-intake-analysis.md#batch28-retry-sources-that-arrived-after-a-missing-input-census)
finds the converse availability error: historical source-missing candidates
were treated as completed attempts and their names excluded after exact sources
became available. Sixteen actual rows suppressed eight later offers, including
shmem_truncate_range. Shared intake now distinguishes missing/source-refused
availability from materialized attempts; actual preparations and refusals still
deduplicate. The public CLI and real history controls are retained beside the
bounded KVM follow-up. A missing source establishes no compiler or ABI verdict
and must not become a permanent name quarantine. This is cold discovery,
not admission credit or a relaxation of any loader/verifier check.


RT's [Batch34 replay](../../experiments/rt-live/image-intake-analysis.md#batch34-apply-the-next-fifteen-admitted-entries-close-the-incomplete-acceptance-attempt)
recurs on a copied command:its scheduler workload still points to the correctly
retired Batch33 build tree,although the exact workload has already been restored
for Batch34. The first host launch fails before KVM with FileNotFoundError;the
corrected retry then finds the first attempt's staging directory and stops with
FileExistsError. Use the restored workload and a fresh owned work path;retain
both failed commands,logs and build snapshots as host diagnostics. Neither
attempt is a verifier rejection or execution result. The ordinary copied recipe
must be updated together with its referenced assets;retaining the right bytes
elsewhere does not repair a stale argument.


The [October18 native-binding class/recovery extract](../experiments/p-asm-files/live-prototype-bulk-20261018/analysis.md) loses borrowed WK compiler tools while scoped comparisons still run. Missing-library/input rows are infrastructure failures,not compiler refusals. Recover40 exact tools from executed-tools.tar.gz (all36 recorded compiler hashes match),the232832-byte derived header IR,call-site facts and controller;keep owned tool files alive rather than relying on the retired build path. Retain only592 compiler rows completed before retirement began and rerun the affected remainder. Actual receipt replay then matches all537 KVM verdict triplets;255 VFS callers advance,16 admit and13 pass the common entry framework. No canonical whole-image IR,BTF or image is copied.


The [October18 P remaining-prototype intake/support CSV](../experiments/p-asm-files/prototype-tail-20261018/analysis.md) finds its old compiler-input aliases dangling after WK retires its build. The4,460-byte native_inline.o in the older configured source build differs from the actual WK input. Borrow the232,832-byte canonical admission artifact instead:its SHA2562ecc8ab4c8660057b2cd85a6fd31ace7728f9aa322920f2b4b9694ed3d6b0629 matches the recorded WK identity. Restore only the2KB archived callsite-type metadata;copy no canonical IR,BTF or image. The mismatched helper is never compiled or loaded. Borrowed pathname existence did not establish the measured compiler input.

The [WK context readmission cut](../../experiments/wk-whole-kernel/context-readmission/wk-context-readmission-20261018T230626Z/analysis.md) compiles against P's repaired image,then its first QEMU invocation cannot boot because the producer retires the original image-build path. The producer's committed retained.csv locates the byte-identical image at its retained path. Borrow that path andcheck the recorded identity;copy no image anddo not rebuild unchanged bodies. The corrected shared verify phase reuses22 actual completed objects inone real KVM guest. Earlier discarded-unit andmissing-kernel-file attempts remain raw;neither is a verifier rejection. Frozen independent readers also keep the original results citation when the raw directory isoutside their temporary source root.
 Both preparation and verify-only replay now resolve the producer's retained image table;the retired-path fallback is removed. A readback resolves the retained ELF andmatches its recorded hash without another guest.

The [October19 accounting evolution preparation](../../experiments/eval/agent-evolution-memory-20261018/accounting/analysis.md) loads both original/proposed getgroups bodies,then the proposal loses intermediate IR after verify/codegen. Two implementations share the native function name;ondemand cleanup used a name→ID map andfinishing the original removed the still-running proposal's files. Bind each Future to its manifest ID. Two host race controls pass;retry only entry preparation,with no original recompile/newbodyguest. Both resulting entry objects are byte-identical to their prior generated objects. This is not a verifier rejection.

The same accounting run then retains an unused RAW plan.json beside the selected
MONOTONIC plan under another name. The measurement archive normalizes the
selected plan to plan.json, creating a duplicate ZIP member; the next arm's
exact input readback refuses it before KVM. Keep the first counted boot as a
diagnostic and supply only the selected plan under the standard plan.json
name. Do not overwrite the consumed archive or disable the readback. Four
fresh matched arms complete using the same actual bodies, entries and client
binary, with no recompilation. The parent analysis and measurement-attempts.csv
retain the failed and successful cohorts separately.

The [October19 pipe source attempt](../experiments/eval/agent-pipe-capacity/analysis.md)
starts from a borrowed SDK that its owner retires after the preceding step.
Retaining just a driver or one plugin is insufficient:the matching source
orchestrator expects DeclaredUnits,source-declarations andsource-control
companions. Those host failures are retained separately from KVM verdicts.
Configured source resolution also maps __wake_up to its actual unity TU,
kernel/sched/build_utility.c,not a nonexistent standalone wait.o recipe.
Borrow canonical images/BTF/IR in place;retain the small compatible frontend
bundle needed by an active scoped run rather than depending on another workstream's
rebuildable tree. The actual mixed frontend/backend identities remain scoped.

The [October19 inode metadata readback](../../experiments/eval/admission-losses-20261019/host-refusals.csv) repeats an input-path assumption:it asks for kernel-build/vmlinux.btf,butthe measured runner’s image_btf() selects kernel-build/vmlinux. The absent-file host parse stops before any guest;the failed reader andexception summary remain under results/wk-open-image-20261019T194106Z/idmap-entry-loss-readback/,whilefull initial stderr wasnot retained. Reading the actual pipeline-selected ELF repairs only metadata inspection;the image isborrowed directly,with0canonical copies/compiler/KVM calls. Do not infer BTF corruption oradmission failure froman invented filename.

The October24 [source-environment repair](../../experiments/p-asm-files/source-environment-20261024/analysis.md) finds four real stable-change functions stopped by an implicit machine-feature path after canonical inputs were archived. Use the explicitly supplied source/image BTF; remove only unavailable implicit assembly facts and retain refusal for alternatives needing them. Ordinary toolkit build names also need to reach preparation without experiment-specific aliases; explicitly staged legacy variants keep priority. The four functions compile, one verifies, and its missing native trace site remains a separate refusal.

The October24 [stock-helper replay](../experiments/p-asm-files/stock-current-task-20261024/analysis.md) loses borrowed WK study frontend libraries during intake. Rebuilding them in P’s capped step scratch and building the component toolkit through shared `entry_tools` completes the matched nine-source replay; the initial partial intake is retained as infrastructure failure. A completed neighbouring workstream’s scratch is not a durable dependency.

The [RT mixed file rollback/CSV](../archive/experiments/rt-linking/mixed-file-rollback-20261024/analysis.md) initially selected an older diagnostic peer object from a directory named final; stock loading refused it before publication. Select the artifact mapped by an actually successful trial receipt, retain that object and its source IR, and still recheck it against the running kernel. Reusing the two successful compiler outputs here gives new independent stock global checks and real file execution; an old directory label is no admission evidence. The failed object and verdict remain separate raw evidence. No runtime signature or provenance gate is needed. The [shared source registry replay](../archive/experiments/rt-linking/shared-source-registry-20261024/analysis.md) also retained the wrong generation of the effects reader for current range controls; the newer comparator correctly refused its older metadata. Replaying those controls with the retained current reader passes; KVM keeps its separately retained reader.

The [October26 scope replay/recovery CSVs](../experiments/compiler/p-verifier-scope-20261026/registration/analysis.md) find a missing 150 MB prepared-image cache blob and one deleted extracted input during 443 paired compilations. The retained prepared image matches its saved hash exactly. The original frozen unit reader re-extracts the missing input from the original prepared image and reproduces its exact saved hash; both cache entries are restored without substituting newer source. The partial failure remains distinct from the completed paired compiler results. No compiler or verifier result is inferred from recovery itself.

The [October26 V closed-ABI replay/CSV](../../experiments/v-linking/f1-closed-abi-20261026/analysis.md) completes KVM, then reporting finds that the older reference run and its frozen-name text files were retired. The original 20,965 selection plans survive in F1’s saved inputs; three retained cohort copies have identical membership. The recovered plans round-trip exactly into three committed CSVs, and a fourth CSV retains both frozen memberships. Every generated row in four earlier F1 reports is reproduced before their configs move to these equivalent inputs. Keep required small reference data as committed extracts rather than depending on raw output that can be retired after publication.

The [RT private-import input audit/CSV](../archive/experiments/rt-linking/scheduler-private-imports-20261026/input-retention.csv) finds that adding original-function exports rebuilds the configured pre-LTO object previously read by the import planner. The initial raw plan and full frontend survive, but that run did not archive the exact earlier object, so its initial planner diagnostic lacks byte-for-byte replay. Final native-build frontends, complete source, native image/IR/ELF, compiler inputs, contracts and paired KVM output are retained independently; they support the accepted nine-method build and observed method. A reusable SDK object is a build product, not a durable input snapshot.

The [RT alias-plan input records/CSV](../archive/experiments/rt-linking/scheduler-alias-plan-20261026/retained-inputs.csv) retain fresh configured frontends and original objects before any later build. The public planner now streams compressed copies of all exact input files into its result directory, including for refused plans. A real tool control rebuilds the input paths after planning and reads back the earlier archived bytes; all eight fresh source/object/image/export inputs also read back after the complete module build. A retained older frontend changes detailed refusal counts against the new wrapper-built objects, so the before/after compiler comparison uses identical fresh inputs and keeps that cached-source diagnostic separate. The previous missing object remains missing; the new archives do not retroactively reproduce it.

The [U wave04 loop/effects continuation](../archive/experiments/u-imports/wave04-protocol-20261026/analysis.md) repeats the retired-reference problem with the old raw frozen-name path. The first effects-only source check exits 2 without a verifier run. A retained name-list copy has the same membership as both current frozen lists; the corrected check admits all 3,707/1,465 unchanged-source effects contracts. Both attempts remain raw. This recovers a source-effects comparison, not a frozen admission or binding replay.

The [U helper/selector continuation](../archive/experiments/u-imports/helper-closure-20261026/analysis.md) rejects an older borrowed node prepared/linked.bc before its source measurement: its e69f9a13 digest differs from the frozen 4fc92675 input. The current WK node alias resolves the recorded 150,372,172-byte image exactly; both controls then use it, and the compressed input is retained with the new analysis. A surviving older path is not the current prepared image; neither the refusal nor recovery changes a compiler verdict.

The [October27 V post-run scratch loss/CSV](../../experiments/v-linking/trace-stream-20261027/scratch-inputs.csv) finds all six recorded kernel image paths absent after six completed KVM phases. Workstream scratch falls from a sampled 39,427,202,011 bytes to roughly 536 MB while the workstream runs only report readers; the actor and removal cause are not established. Completed transport receipts, workload output and entry records remain retained, so the measured runs need no repeat. The run config records the missing paths and existing archived recovery candidates. Those candidates are not claimed as restored or byte-matched images: recover matching frozen images before another guest, and preserve this post-run loss separately from execution results.

The [October27 V restored input execution and CSVs](../../experiments/v-linking/recovered-execution-20261027/analysis.md) resolves the preceding post-run scratch loss using the accepted experiments' archived replay records. Thirteen executable inputs, including five images, are restored without a build; the recorded epoch-image digest matches, while unrecorded old-cache digests stay unclaimed. Fresh F1, 256 migration cycles and 2,048 task transitions pass all six KVM phases. A new compressed bundle retains all 21 execution input files and reads back every member exactly, with original paths recorded for selective restoration. Archived F1/journal metadata and older report references are extracted in place; merely restoring the images would leave the task resident manifest and report inventories missing. No product source, runtime check, compiler/verifier rule or budget changes.

U's [wave38 class replay](../archive/experiments/u-imports/wave38-20261027/analysis.md) encountered the same dependency trap after compilation: forty-two compiler links and old image paths lost their backing scratch. The maintainer identified the node-disk guard's deletion of inputs idle for 30 minutes to six hours under space pressure; its revised interval is 12 to 24 hours. All 44 measured compiler artifacts and both exact images were recovered from retained outputs, independently hashed, and copied as regular files with the selected prepared inputs and checker under /workspaces/u-inputs/wave38-20261027. The separate effects reader is recovered from retained source and checked against the saved models. The original preparation worker's missing exit remains unexplained; the maintainer's statement explains removed inputs, not that worker's disappearance. Raw recovery records, the resumed successful preparation and all 264 KVM verdicts remain in results/u-wave38-20261027/. A path manifest or symlink alone did not preserve these reusable bytes.

The [October27 P scope-input recovery and CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/scope-input-recovery/analysis.md) finds 23,777 dangling compiled-unit cache links across the four historical populations. The surviving provider archive has the same baseline function IDs, but 1,984 member hashes differ from the original inputs; a same-ID substitution therefore cannot recover the measured files. Recovery matches uncompressed content hashes across retained populations and archive members, restores 21,750 paths and retains readable links as regular files. The remaining 2,027 missing paths stay explicit, including frozen-list members, and no complete input aggregate or fresh verifier result is claimed. Controls reject both incorrect archived bytes and a different-content member with a coincident ID, and preserve original link identities through partial retries. Missing paths do not establish who removed their backing files. The separately retained current WK population supports new measurements; it does not retroactively replace the historical inputs.

The [RT proc lookup continuation and CSVs](../archive/experiments/rt-linking/proc-base-bindings-20261027/analysis.md) records an active SDK cache loss: source/build headers, the source reader and original caller IR disappeared while interface tests ran; the cause was not established. Restore the original caller IR from its existing raw archive, preserve the exact configuration/image/native IR/ELF/symbols, and reuse the actual compiled fixture modules with their saved source IR. Rebuilt reader models match the original models for both methods. For the broader diagnostic, read each native builder's retained full source unit and apply the existing stock source preparation, rather than reconstructing an assumed original from missing recipes. The new input path preserves every frozen source name and passes real KVM regression; it is not an admission or binding replay proof.

The [ORGC driver comparison](../experiments/organization/orgc-compiler-driver-20261027/whole-kernel/analysis.md)
encounters 62 missing lowered inputs and 503 missing original objects within
the older checkpoint's selected compiled-name union. The newer retained
checkpoint has every selected input and object, and all 3,610 compiled union
members match through direct and driver invocation and against saved ELF bytes.
This completes the newer checkpoint comparison; it does not recover the older
missing bytes or turn its saved earlier-stage failures into fresh results.

The [V entry-link input retention and CSV](../../experiments/v-linking/entry-link-20261027/analysis.md) records the maintainer's later attribution of the October27 loss to the node-disk guard, which had removed scratch idle for 30 minutes to six hours. The guard now uses twelve to twenty-four hours. All 21 recovered frozen execution inputs now also have regular files under `/workspaces/v-inputs/frozen-journal-20261027/`; the new kernel, module, BPF objects and loaders stay under `/workspaces/v-inputs/entry-link-20261027/`. The final guest archive is read back exactly, while Kbuild objects and intermediate module files remain regenerable node caches. This resolves the earlier missing-input state without changing the historical measurements.

The [October 28 operations/network image and CSVs](../experiments/wk/wk-component-operations-network-20261028/analysis.md) retain the prepared SDK before node-cache retirement. The first tar exits 1 with a parent-directory change diagnostic while a guest stages in that same build directory. Preserve the failed archive and log; name the completed build members explicitly so the parent itself is not read as an archive member. The second archive succeeds, and its image, configuration, ELF, exports and Makefile match the actual build. Neither the kernel nor a guest is rerun. This checks the retained inputs; moving the SDK and building a module from it remain untested.

The [V unpadded-entry controls and CSV](../../experiments/v-linking/notrace-20261028/analysis.md) repeat an evolving-input problem with a controller rather than a cache: after a passing 49-check preliminary baseline guest, adding verified-BPF controls rebuilt the same controller path before retaining its earlier binary. The preliminary output remains, but its exact controller binary is not recovered or claimed. A second baseline guest uses the final retained controller/module/BPF object and independently passes all 49 checks; only that final matched baseline supports the entry-coverage comparison. Keep each consumed controller under a distinct durable input path before rebuilding it. This changes neither the earlier guest's actual output nor any compiler/verifier verdict.

The V L5 private-user preparation repeats SDK cache loss: generated headers
survived, but Kbuild's `scripts/basic/fixdep` had disappeared from the node
cache. The failed module build is retained in
`results/v-l5-private-users/prepare02.log`; it supplies no compiler or verifier
verdict. Extracting the already retained
`/workspaces/v-inputs/l5-pointer-core/generated-sdk.tar.gz` into the original
build directory restored the tools and headers together. The final module
sources, prepared images and commands remain under
`/workspaces/v-inputs/l5-private-users/`; regenerable Kbuild objects stay in
`/var/tmp`. The workstream config names the reusable SDK archive explicitly.

The October 31 [AOT input handoff](../../experiments/aot/a3d/input-handoff/analysis.md) finds durable JIT exports whose `data` references still name retired preparation scratch. The existing export collector must pin sidecars beside the objects before publishing its manifest. SECTION's saved relocatable image retains the compiler-created pool sections, so upstream objcopy can recover their exact data and relocations without inventing pool contents. The initial repaired full production link and saved-image boot comparison pass. TEST then rebuilds the full image through Kbuild and boots the newly packaged output successfully in `20261031T184149Z`; this closes the fresh-build evidence gap for that cohort, without identifying who removed the scratch or claiming an ordered A3d rung.

The [rung3 acceptance and CSV](../../experiments/aot/a3d/rung3/analysis.md)
records a retained Native36 link whose KCFLAGS still named the older
minimal-rung frontend plugin. That file was absent, so the first corrected
B stopped before guest launch despite a complete export and passing A.
A retained network frontend binary matched the Native36 LTO plugin and
rung1-current frontend byte for byte. Restoring those bytes at the
recorded path, then running a focused Clang load/section check, allowed
the unchanged production link and Native36/AOT50 KVM comparison to pass.
The earlier missing-input failure remains in the raw run.
