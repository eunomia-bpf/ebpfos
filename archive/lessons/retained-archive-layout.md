# Retained archive layout

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="archive-relocation"></a>
<a id="archive-relocation--archiving-runners-can-break-repository-lookup"></a>
# Archiving runners can break repository lookup

The recorded failure or scope limit shows why archiving runners can break repository lookup.

<a id="archive-relocation--what-happened"></a>
## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Fixed-depth parent lookups point into `archive/history/` after relocation; aliases do not help when a runner resolves its path or changes to its physical directory.
Retained runners now locate the repository by `CONTRIBUTING.md` / git; canonical inputs and original commands remain at their existing paths.
Evidence: `results/docs-archive-root-20261010.tar.gz` (six old/new-path controls; no census or KVM run); relocation rule: `CONTRIBUTING.md`, Git workflow.

The [October27 evaluation consolidation](../archive/experiments/org-20261027/evaluation/analysis.md) catches a related launch-layout dependency: current census modules become libraries, while the regression framework overlays them into a historical tree that still executes script files. Preserve that historical entry protocol in its generated overlays and retain the shared argument helper. A real host subprocess control verifies that the archived controller enters exactly once; no compiler or KVM rerun is implied. The initial help/report readbacks also retain their fixed-depth scratch-root failures and corrected repository-location setup.

<a id="archive-relocation--root-cause"></a>
## Root cause

Relocation changed the meaning of fixed-depth repository lookup.

<a id="archive-relocation--options-and-trade-offs"></a>
## Options and trade-offs

Keeping physical-path assumptions is cheap but breaks archived launchers. Searching for the repository marker costs a small startup lookup and preserves original input locations without copies or altered compiler semantics. Historical scripts are diagnostics, not restored product paths.

<a id="archive-relocation--decision-and-rule-location"></a>
## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

<a id="archive-relocation--compressed-evidence-links"></a>
## Compressed evidence links

On 2026-10-10, raw-directory compression also broke front-page evidence links.
The completed WK summary and both core-size controls remained in their
`.tar.gz` archives. The WK member `wk-20261009T212020Z/summary.json.gz`
still records 13,893 compiled, 2,829 admitted and 2,602 closure-complete;
no result changed. The [core report](../../experiments/proto/archive/native-abi/core-verifier-size/analysis.md)
now links its retained archives, including the explicitly invalid earlier
selection. [Repair audit](../../results/docs-cleanup-core-evidence-links-20261010.tar.gz)
retains the old/new page and archive member checks.

The [M2 reader](../../experiments/m2-busybox-set/join_wk.py) already resolves
missing directory names to retained archives and streams members. Original
commands continue to work without expanding raw outputs or copying canonical
inputs. This follow-up repaired navigation; no compiler or KVM run occurred.

On 2026-10-10 the H1 consolidation check found a newly published [data report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md) copied links from an archived lessons index verbatim. Those relative targets now resolved below the data-report directory, and one target named a deleted detailed DMTCP lesson. The report had been published by [b1302b2c](https://github.com/eunomia-bpf/ebpfos/commit/b1302b2c6146ee87fbb6046edec60542fac96bd3). Current lesson links now use the report's actual relative base; the consolidated item links its [immutable original](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/dmtcp-shared-result-mapping.md). The [existing CSV](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.001.csv) retains the original extracted strings unchanged. No raw output was created, deleted or rerun for this navigation repair.

Relocated source excerpts can contain meaningful historical text and unusable live navigation at once. Updating rendered targets costs a small documentation change; retaining immutable originals preserves the old evidence without recreating retired files. Treating every copied relative URL as current breaks navigation, while changing the extracted source records would alter the archival observation. This repair affects report readability, not source semantics, verifier admission or performance; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns preservation of the actual observations.

The same presentation defect recurred in the [reader refresh c5904522](https://github.com/eunomia-bpf/ebpfos/commit/c59045221), after [a69ec0f1](https://github.com/eunomia-bpf/ebpfos/commit/a69ec0f19) had repaired it. The regenerated report again copied the four relative lesson targets, including the consolidated DMTCP item. The H1 committed-link check caught the recurrence; the rendered links were repaired again, and the adjacent CSV's bytes were checked unchanged. Inference: regenerating a report from historical extracted strings can undo a presentation-only repair, so refreshed rendered links need resolving from their actual directory. This remains a navigation fix, with no new execution, data collection or compiler policy. [Affected report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md).

<a id="archive-relocation--notice-it-early"></a>
## Notice it early

Run both original and archived paths; check resolved working directory before touching outputs.

<a id="archive-relocation--related-lessons"></a>
## Related lessons

[transitional removal](transitional-removal.md), [canonical inputs tmp](canonical-inputs-tmp.md).

Check copied index links from the report's actual directory, including targets consolidated after the source snapshot. Keep the source extract intact while fixing presentation links. [Observed report](../history/data/docs-cleanup-overflow-lesson-index-20261010.tar.gz.md), [consolidation mapping](../history/before-2026-10-consolidation.csv).

<a id="archive-relocation--themed-prototype-archive-2026-10-17"></a>
## Themed prototype archive, 2026-10-17

The [repository organization record](../history/2026-10-28-repository-layout-record.md) relocates 711 reviewed
S/N prototypes. Checking directory existence and Python syntax alone misses
cross-theme sibling references, relative C++ includes and copied-source
snapshots. The retained sources now discover the repository marker, keep
snapshot directories aligned with repository-relative includes, and refer to
neighboring fixtures in their actual theme. Historical evidence strings retain
the old source coordinates. The same record reports host navigation, include,
root and snapshot checks; no prototype execution or KVM result follows.

<a id="archive-relocation--runtime-source-organization-2026-10-25"></a>
## Runtime source organization, 2026-10-25

The [runtime move](../archive/experiments/org-20261025/runtime/analysis.md) caught a path collision: `runtime/compiled` names both source and a guest-output directory, and `runtime/compiled-entry-drain` occurs inside an archived prototype path. A broad directory replacement changed receipt lookup; the source-handoff control caught it before commit. Source paths now follow the move while recorded result paths and explicit historical Git lookups retain their original coordinates. Relative includes and repository-root lookups are checked with the moved controls. This is the same relocation problem, without a new compiler or admission rule.


<a id="archive-member-root-versus-filesystem-path"></a>
<a id="archive-member-root-versus-filesystem-path--a-filesystem-path-did-not-name-the-retained-tar-member"></a>
# A filesystem path did not name the retained tar member

An archive can retain every original file while its member names start below the filesystem path used to create it. Looking up `results/<run>/...` in a tar rooted at `<run>/...` then fails before byte validation. The [typed-store retirement extract](../archive/experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) records this observed lookup error and the successful relative-path retry.

<a id="archive-member-root-versus-filesystem-path--what-happened"></a>
## What happened

On 2026-10-10, [630cd336](https://github.com/eunomia-bpf/ebpfos/commit/630cd336fa3a45085e694b58c3fdc88716b5ebea) recorded a first validation lookup with an extra `results/` prefix. KeyError left raw intact. Correcting the lookup to the explicit tar root verified byte equality before raw-directory deletion. The [five-row CSV](../archive/experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) records the 89-file, 2,155,494-byte archive `results/u-typed-pointer-stores-20261010.tar.gz`, earlier pushed analysis/extract commit `2fd4a2c87`, and removal of two rejected workstream-owned builds. It reports no canonical input copied or deleted. The original lookup traceback is not reproduced in that CSV; this lesson attributes the failure to its retained retirement record, rather than inventing a fuller diagnostic.

The same representation trap recurred in WK's [packed-cache readback and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md). Its first host audit opened `results/wk-20261010T110731Z/compile/0/assembly-requirements.gz`, but the completed compile phase had bundled that payload into `compile.zip` as `0/assembly-requirements.gz`. Raw `packed-cache-restore/audit-first.py.gz` and `audit-first.log.gz` retain the `FileNotFoundError`. Corrected member-relative ZIP reads compare all four arms' 17,056 files against actual parent objects, units and stage logs; no compiler/KVM calls or archive expansion are needed. The evidence was retained until the successful readback and publication.

<a id="archive-member-root-versus-filesystem-path--root-cause"></a>
## Root cause

The recorded filesystem prefix was outside the archive's explicit member root. Treating the filesystem path as a member identity produced the failed lookup. This is the explanation in the [validation_retry row](../archive/experiments/u-imports/typed-pointer-stores-retirement-20261010.csv), not evidence that bytes were missing or corrupt.

<a id="archive-member-root-versus-filesystem-path--options-and-trade-offs"></a>
## Options and trade-offs

- **Use the original filesystem path unchanged:** convenient, but fails this actual member lookup and cannot establish archival equality.
- **Expand/copy an archive to recreate the path:** costs shared disk and adds cleanup work without improving compiler semantics or stock admission; it is unnecessary for member validation.
- **Resolve from the explicit member root and compare retained bytes:** the successful choice preserves evidence without expansion. It costs a small reader correction and byte-validation work, protects this observed evidence-loss risk, and fits [CONTRIBUTING.md](../../CONTRIBUTING.md). No verifier or kernel performance result follows.

<a id="archive-member-root-versus-filesystem-path--decision-and-rule-location"></a>
## Decision and rule location

The [retirement record](../archive/experiments/u-imports/typed-pointer-stores-retirement-20261010.csv) owns the corrected lookup outcome. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication before raw deletion; this lesson adds no identity gate or compiler rule. The unsafe typed-store candidate remains a separate [read-facts lesson](typed-store-read-facts.md).

<a id="archive-member-root-versus-filesystem-path--notice-it-early"></a>
## Notice it early

Inspect the actual tar member root before translating a source path, and validate the existing members without extracting large inputs. A lookup exception must retain the raw directory until the corrected check succeeds. This proposed early check follows the [observed failed/successful validation](../archive/experiments/u-imports/typed-pointer-stores-retirement-20261010.csv).

<a id="archive-member-root-versus-filesystem-path--related-lessons"></a>
## Related lessons

[Archive relocation](retained-archive-layout.md#archive-relocation), [nested guest logs](retained-archive-layout.md#nested-guest-log-archives), [publication before retirement](raw-retention-before-data-publication.md), and [canonical inputs](canonical-inputs-tmp.md).


<a id="archive-member-root-versus-filesystem-path--runtime-input-archives-retain-different-source-rootsoctober17"></a>
## Runtime input archives retain different source roots,October17

The [364-entry coverage setup and diagnostics](../history/wk-runs/wk-linked364-20261017T050549Z/analysis.md) encounters runtime-source/ in the actual RT cpu-offers inputs.zip,where the earlier CPU-arrivals runtime-inputs.zip uses source/. The generic observation reader now selects an existing exact member under either recorded root before its existing image-input fallback. Host checks read all5 required source files from both actual archives. No source body is invented,and archive selection does not establish execution. The launcher also initially guessed runtime364 from cohort364,although the actual unchanged aa83 image remains under runtime358;that failed before QEMU. The corrected launch borrows the real image and retains its measured hash rather than manufacturing a cohort-derived image path.

The [October17 ordinary-import replay readback](../../experiments/wk-whole-kernel/ordinary-imports/replay-readback.csv) repeats the member-spelling trap in a compiler include graph:clang reports paths containing`../`,while Python ZIP writing normalizes those components. The first158-member name-set check stops before any retirement;raw`results/wk-ordinary-imports-20261017T160739Z/archive-first-readback.json.gz`retains it. Resolving repository dependency paths before assigning archive names then compares all158 actual members byte-for-byte. The actual objects,canonical input references and KVM verdicts are unchanged.


<a id="nested-guest-log-archives"></a>
<a id="nested-guest-log-archives--guest-outcomes-inside-nested-archives"></a>
# Guest outcomes inside nested archives

Reading the outer console of a run directory can miss workload observations
stored in a nested guest-log archive. An extract can then contain a successful
exit and recovery metadata with no warning, yet omit the data needed to
understand what the guest actually did.

<a id="nested-guest-log-archives--what-happened"></a>
## What happened

On 2026-10-10, [286ced89](https://github.com/eunomia-bpf/ebpfos/commit/286ced89)
published the corrected DMA observations and this reader lesson.
The [in-flight DMA reprogramming record](../history/data/px3-device-inflight-reprogram-20261010-01.md) stored its device observations, case outcomes and timings in `results/px3-device-inflight-reprogram-20261010-01/guest-logs-recovered.tar.gz`, inside a raw run directory. The first result reader selected the outer console exit and recovery metadata but skipped that archive. Its extract therefore lacked the workload observations despite having no extraction warning.

On 2026-10-10 the reporting reader was corrected to stream regular members of `guest-logs*.tar.gz` / `.tar.xz` through the existing text reader. It preserves archive/member coordinates and recognizes the observed prototype device and case markers. The corrected adjacent CSV retains the DMA modes, destinations, completion outcomes and timing fields. Validation compared the extracted device, case and result lines against a separate streamed reading of `kernel.log`. No archive member was installed on disk and no guest was rerun. Compiler inputs and images remain excluded from copying.

<a id="nested-guest-log-archives--root-cause"></a>
## Root cause

The directory reader treated the outer console as sufficient text evidence
and did not enter the observed nested archive. Recognizing the archive's
successful recovery did not read its workload members. The corrected
[analysis and CSV](../history/data/px3-device-inflight-reprogram-20261010-01.md)
retain member/line coordinates and actual native DMA scope.

The original transport error is separate: a shutdown notice interrupted the base64 archive in the serial console. The run retains the original console, decoder error and recovery metadata; the recovered gzip payload passed its checksum check. The [serial-record lesson](interleaved-serial-records.md) describes the same observed trap and the limits of repairing only an exact known insertion. A repaired transport and a zero exit do not replace the workload observations.

<a id="nested-guest-log-archives--options-and-trade-offs"></a>
## Options and trade-offs

Keeping only outer-console fields is cheap but loses already retained
workload evidence. Extracting all members to disk simplifies inspection but
consumes shared storage and risks copying large compiler inputs. Streaming
regular guest-log members through the existing reader costs decompression
and format handling without installing them; this was chosen. Restricting
the reader to the observed log archive families keeps scope explicit, so
unsupported formats must still be reported unresolved. None changes Linux
effects, stock acceptance or runtime speed. It supports
[Design Measurement](../../docs/design.md) without claiming an independent rerun or
promoting archive contents into a proof.

<a id="nested-guest-log-archives--decision-and-rule-location"></a>
## Decision and rule location

The reporting reader streams the observed `guest-logs` archive formats and
preserves member coordinates. The corrected data analysis cites its extract;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication and raw
retirement. No product admission check or compiler rule follows.

<a id="nested-guest-log-archives--notice-it-early"></a>
## Notice it early

When reviewing a directory, list its nested guest-log archive before deciding that the console is the complete evidence. Keep the original transport failure alongside the recovered outcomes. [Execution evidence](../../CONTRIBUTING.md) owns publication and raw retirement; this lesson adds no admission rule.

Compare selected case/result lines against a separately streamed workload
member before declaring extraction complete. Distinguish transport recovery,
guest exit, measured device observations and missing identities.

<a id="nested-guest-log-archives--related-lessons"></a>
## Related lessons

- [Interleaved serial records](interleaved-serial-records.md).
- [Nested compressed tables](nested-compressed-table-extraction.md).
- [Streaming tar text adapter](streaming-tar-text-wrapper.md).
- [Raw retention before publication](raw-retention-before-data-publication.md).
- [Device reprogramming](device-reprogramming-kept-original-dma.md).

The later [DMA interrupt-identity control](../history/data/px3-device-irq-completion-identity-20261010-01.md) also stores separate `PX3_DMAIRQ_IRQ` records inside the nested archive. Selecting only device, case and final-result markers omitted the handler register observations, buffer contents, execution context and elapsed time. The reader now selects the observed IRQ marker too; its corrected CSV was compared against the original nested log with line coordinates. The [device lesson](device-irq-status-versus-transfer-identity.md) owns the OS finding: sticky interrupt status does not identify the newly submitted transfer. This correction changes reporting only and reruns no guest.

The [second compare/exchange alignment run](../history/data/px3-cmpxchg16b-alignment-faults-20261010-02.md) supplied complete declared CPU/kernel log members before its nested tar enumeration failed with unexpected end of data. The whole-run exception handler initially replaced all observations with one error marker. A targeted streamed read now retains the structured kernel cases and result in an adjacent CSV while preserving the original error and raw hold. Selected readable members do not establish whole-archive integrity; any exact transport repair still needs separate validation. This was an extraction correction, with no guest rerun or reconstructed missing bytes.

The compare/exchange owner subsequently published a separate recovered archive after removing its exact shutdown insertion, retaining the original CRC-failed archive. The data review reads the recovered gzip through checksum and tar completion. Its CPU member and structured workload lines agree with the readable originals, but trailing non-workload kernel text differs; readable member lengths alone did not establish byte equality or integrity. The [recovery CSV](../history/data/px3-cmpxchg16b-alignment-faults-20261010-02.recovery.csv) records the failure and these separate comparisons. This resolves the archive-integrity hold for published key data without suppressing the error or rerunning a guest. The first run's distinct lost printk records remain unrecoverable and are documented by the [log-capacity lesson](printk-buffer-drops-completed-cases.md).

The [bit-string page-boundary control](../history/data/px3-bit-index-page-boundary-20261010-01.md) repeats the nested archive failure. Its original tar stops while reading the declared kernel member; the generic run-level fallback records only that read error, losing already collected observations from its preview. The original failure extract remains intact. A targeted read of the owner's separate recovered archive passes full gzip checksum and tar completion; its supplemental case CSV retains unique workload cases and agrees with the aggregate. No complete original/recovered byte equality is claimed, no guest reruns, and this targeted recovery does not establish that the generic failure fallback is repaired. Raw retirement still requires published key data and the age rule.

The [first REP-store attempt](../history/data/px3-rep-stos-fault-progress-20261010-01.md) ends with a saved guest status but no `LOGS_END` and no decoded guest-log archive. An incomplete transport export cannot supply per-case outcomes merely because the guest exits zero. Its raw remains held and its CSV states the missing boundary; the separately completed second run has its own archive and outcomes, without retroactively validating the first attempt.

The [October 9 atomic-alignment record](../history/data/p-atomic-access-align-20261009.tar.gz.md) repeats this omission with `atomic-only-kvm.tar.gz`, outside the previously recognized `guest-logs` naming family. The old outer extract recorded compiler diagnostics but no nested guest cases. Its supplemental CSV now streams commands, source/image identities, admission/verifier observations and complete native/BPF CASE records with archive/member coordinates. An independent comparison of the saved case payloads matches the nested summary. Canonical-image admission and native execution are separate from the U-image eBPF execution; the successful fixture supplies no measured whole-image admission gain. The analysis and extract repair reporting, with no guest rerun, image copying or claim that every generic archive reader is fixed.

The [byte-region record](../history/data/p-byte-regions-20261009.tar.gz.md) repeats the naming omission with `alias-fixture-kvm.tar.gz` and `pre-pointer-control-kvm.tar.gz`. Separate supplemental CSVs preserve both attempts, complete saved CASE records, commands and verifier results; independent saved-payload comparisons agree with their summaries. The outer saved note classifies earlier native comparisons as diagnostics because of an invalid word-array alias. [That oracle limitation](native-word-array-alias-oracle.md) remains visible; recovering matching nested observations does not validate the source or establish the reported later fixture's execution. No guest was rerun and no general archive-reader repair is claimed.

The [October26 loader-record controls and CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/packed-records/analysis.md) add nested per-loader gzip/tar triplets to prevent output ENOSPC. The existing result reader now enters those members, checks complete inner gzip data before exposing records, and waits for complete outer decoding before writing verdict-cache evidence. Damaged records stay incomplete; a failed outer archive supplies no recovered verdict, while other valid archives remain available. Original flat and concatenated-gzip records remain supported. The frozen-name check uses explicitly synthetic transport metadata, and only the separately named positive KVM control establishes preserved actual admission.


<a id="compact-archive-lost-report-metadata"></a>
<a id="compact-archive-lost-report-metadata--compact-archival-dropped-metadata-needed-to-reproduce-the-report"></a>
# Compact archival dropped metadata needed to reproduce the report

Publishing an analysis before deleting raw is insufficient if later compact archival drops the metadata that reproduces the published analysis and CSV. A later refresh can then silently remove previously measured or diagnostic fields despite preserving the main summary.

<a id="compact-archive-lost-report-metadata--what-happened"></a>
## What happened

On 2026-10-10 [4e77e96e](https://github.com/eunomia-bpf/ebpfos/commit/4e77e96e) repaired a WK host archival control. It used the active `035509` compiler checkpoint and host-test metadata with a fixture completed summary. The compact archive omitted `progress.json.gz`, `compiler-checkpoint.json.gz` and `evidence-control.json.gz`; regenerating publication dropped the host-test CSV row. The preservation list now retains these inputs plus actual batch/single-pass interruption records. After repair live and archived analysis/CSV agree exactly, and 85 WK host tests pass. These are host diagnostics, including mocked orchestration; no new stock load or runtime execution was established.

The [frozen analysis](https://github.com/eunomia-bpf/ebpfos/blob/926ae33a/docs/history/wk-runs/wk-20261010T035509Z.md) and [CSV](https://github.com/eunomia-bpf/ebpfos/blob/926ae33a/docs/history/wk-runs/wk-20261010T035509Z.csv) retain three fields missing before repair, zero afterward and exact extract equality. `results/wk-20261010T035509Z/` retains `archive-metadata-before.json.gz`, `archive-metadata-after.json.gz`, the compressed reproduction script and new test log; the prior 84-test log remains separate. The active batch's full stock/closure result was still pending.

<a id="compact-archive-lost-report-metadata--root-cause"></a>
## Root cause

The October 11 [completed-clock control and CSV](../history/wk-runs/wk-clock-retention-20261011T003940Z.md)
records a recurrence: both completed L1 compact archives omitted final cache
clocks, retaining only the earlier pre-report snapshots. Actual raw metrics
show 8,073.508889s and 6,217.766635s; losing them would erase the distinction
after raw retention. A derived three-field `completed-clock.json.gz` now
preserves the measured clock and its scope through first publication/retention,
before cache pruning. It is produced only from `complete=true`; large GC
manifests are omitted. Both real live/archived analysis and CSV pairs agree
exactly after repair; six focused evidence tests and 130 full host tests pass.
No new KVM or admission follows from this metadata repair, and the few-minute
changed-rule target remains unmet.

The compact metadata list predated report inputs for partial checkpoints and host controls. Source inspection and the before/after control show that archival and report generation disagreed about which records remained necessary. This differs from deleting raw before publication: here a retained compact representation could not reproduce the existing publication.

<a id="compact-archive-lost-report-metadata--options-and-trade-offs"></a>
## Options and trade-offs

Keeping all raw protects recoverability at substantial shared-disk cost. Retaining the report's actual small inputs preserves existing output at modest storage and maintenance effort. Keeping only a completed summary is simpler but loses partial, interruption and host-diagnostic distinctions. Storing just rendered documents prevents their accidental disappearance but cannot reproduce their calculations. The chosen existing-metadata repair fits [Design P9/Measurement](../../docs/design.md) and changes no Linux behavior, stock verifier policy or runtime speed. The fixture equality control is evidence for this observed report bug, not an extra product identity gate.

<a id="compact-archive-lost-report-metadata--decision-and-rule-location"></a>
## Decision and rule location

[WK retention](../../tools/eval/whole_image/retention.py) owns the compact metadata list, and [WK evidence](../../tools/eval/whole_image/evidence.py) reads live or archived inputs. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns publication before deletion. Published incomplete observations remain explicitly incomplete after archival.

<a id="compact-archive-lost-report-metadata--notice-it-early"></a>
## Notice it early

Render a report from live inputs and from the compact archive, comparing the actual analysis/CSV before removing payloads. Include partial compiler checkpoints, host controls and interruption records; a successful completed-summary-only fixture would miss this defect. Check phase scope separately from archival equality.

<a id="compact-archive-lost-report-metadata--related-lessons"></a>
## Related lessons

[Publication before deletion](raw-retention-before-data-publication.md), [interrupted replay](interrupted-replay-request.md), [reader restart publication](reader-restart-unpublished-records.md), [archive overlay order](retained-archive-layout.md#archive-overlay-order), [disk pressure](../../docs/dev/lessons/disk-pressure.md).


<a id="archive-overlay-order"></a>
<a id="archive-overlay-order--restoring-a-base-archive-overwrote-newer-compiled-objects"></a>
# Restoring a base archive overwrote newer compiled objects

An incremental experiment archive can contain a base object set and several later replacements. Extracting them in the wrong order reconstructs an old experiment while leaving the newest table beside it.

<a id="archive-overlay-order--what-happened"></a>
## What happened

The [complete 2026-10-06 per-CPU storage record](../history/toolchain-before-end-state/v-native-read-trials/BTF-PERCPU-STORAGE.md) reports restoring 790 objects from a base and later linkage/container/join deltas. The first reconstruction applied the base after a delta and overwrote 66 newer objects. Comparing restored object hashes with the recorded last census caught the error before any guest loaded them. Restoring the base first and chronological deltas afterward made all 790 match. The ensuing paired run remained 790 built/22 admitted with zero new admission and 21 clean exercised providers; none of the 84 changed targets ran. Raw: `results/v-scalar-origins-6531-20261006.tar.gz`.

<a id="archive-overlay-order--root-cause"></a>
## Root cause

Inference: archive extraction was treated as unordered retention rather than replay of successive object replacements. File presence and an intact gzip stream did not identify the intended final object set.

<a id="archive-overlay-order--options-and-trade-offs"></a>
## Options and trade-offs

Full archives are simpler to restore but duplicate large outputs. Base-plus-delta retention saves disk and requires ordered reconstruction and checks against actual previously recorded objects. A gzip integrity check detects transport damage but cannot detect a valid older payload. The hash comparison here catches an observed substitution bug; it is experiment verification, not a new admission signature or product provenance gate. It preserves source/stock measurements under [CONTRIBUTING.md](../../CONTRIBUTING.md) and [Design Measurement](../../docs/design.md), with archive effort but no runtime performance claim.

<a id="archive-overlay-order--decision-and-rule-location"></a>
## Decision and rule location

The reconstruction was corrected before loading. [Implementation disk policy](../../docs/implementation.md) requires compressed raw output and canonical inputs used in place; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest actual compiler/verifier identities. The observed overlay error is repaired.

<a id="archive-overlay-order--notice-it-early"></a>
## Notice it early

Reconstruct into an owned directory, apply the base before replacements, and compare the actual objects with the selected outcome table before interpreting a replay. Do not overwrite or relabel the historical source archive.


<!-- End of merged records. -->
