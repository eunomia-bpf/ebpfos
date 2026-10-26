# Guest outcomes inside nested archives

Reading the outer console of a run directory can miss workload observations
stored in a nested guest-log archive. An extract can then contain a successful
exit and recovery metadata with no warning, yet omit the data needed to
understand what the guest actually did.

## What happened

On 2026-10-10, [286ced89](https://github.com/eunomia-bpf/ebpfos/commit/286ced89)
published the corrected DMA observations and this reader lesson.
The [in-flight DMA reprogramming record](../history/data/px3-device-inflight-reprogram-20261010-01.md) stored its device observations, case outcomes and timings in `results/px3-device-inflight-reprogram-20261010-01/guest-logs-recovered.tar.gz`, inside a raw run directory. The first result reader selected the outer console exit and recovery metadata but skipped that archive. Its extract therefore lacked the workload observations despite having no extraction warning.

On 2026-10-10 the reporting reader was corrected to stream regular members of `guest-logs*.tar.gz` / `.tar.xz` through the existing text reader. It preserves archive/member coordinates and recognizes the observed prototype device and case markers. The corrected adjacent CSV retains the DMA modes, destinations, completion outcomes and timing fields. Validation compared the extracted device, case and result lines against a separate streamed reading of `kernel.log`. No archive member was installed on disk and no guest was rerun. Compiler inputs and images remain excluded from copying.

## Root cause

The directory reader treated the outer console as sufficient text evidence
and did not enter the observed nested archive. Recognizing the archive's
successful recovery did not read its workload members. The corrected
[analysis and CSV](../history/data/px3-device-inflight-reprogram-20261010-01.md)
retain member/line coordinates and actual native DMA scope.

The original transport error is separate: a shutdown notice interrupted the base64 archive in the serial console. The run retains the original console, decoder error and recovery metadata; the recovered gzip payload passed its checksum check. The [serial-record lesson](interleaved-serial-records.md) describes the same observed trap and the limits of repairing only an exact known insertion. A repaired transport and a zero exit do not replace the workload observations.

## Options and trade-offs

Keeping only outer-console fields is cheap but loses already retained
workload evidence. Extracting all members to disk simplifies inspection but
consumes shared storage and risks copying large compiler inputs. Streaming
regular guest-log members through the existing reader costs decompression
and format handling without installing them; this was chosen. Restricting
the reader to the observed log archive families keeps scope explicit, so
unsupported formats must still be reported unresolved. None changes Linux
effects, stock acceptance or runtime speed. It supports
[Design Measurement](../design.md) without claiming an independent rerun or
promoting archive contents into a proof.

## Decision and rule location

The reporting reader streams the observed `guest-logs` archive formats and
preserves member coordinates. The corrected data analysis cites its extract;
[AGENTS.md Execution evidence](../../AGENTS.md) owns publication and raw
retirement. No product admission check or compiler rule follows.

## Notice it early

When reviewing a directory, list its nested guest-log archive before deciding that the console is the complete evidence. Keep the original transport failure alongside the recovered outcomes. [Execution evidence](../../AGENTS.md) owns publication and raw retirement; this lesson adds no admission rule.

Compare selected case/result lines against a separately streamed workload
member before declaring extraction complete. Distinguish transport recovery,
guest exit, measured device observations and missing identities.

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

The [October26 loader-record controls and CSVs](../../experiments/p-verifier-scope-20261026/current-source/packed-records/analysis.md) add nested per-loader gzip/tar triplets to prevent output ENOSPC. The existing result reader now enters those members, checks complete inner gzip data before exposing records, and waits for complete outer decoding before writing verdict-cache evidence. Damaged records stay incomplete; a failed outer archive supplies no recovered verdict, while other valid archives remain available. Original flat and concatenated-gzip records remain supported. The frozen-name check uses explicitly synthetic transport metadata, and only the separately named positive KVM control establishes preserved actual admission.
