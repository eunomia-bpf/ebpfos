# An empty extract missed a completed host-test summary

A result reader can report no recovered observations even when the retained log contains a test count, elapsed time and completion summary. That extraction outcome describes the reader's coverage, not whether the tests ran; recovering the fields must still preserve their host-only scope.

## What happened

On 2026-10-10 [3a338c64](https://github.com/eunomia-bpf/ebpfos/commit/3a338c64) reread `results/u-kfifo-final-host-tests-20261007.tar.gz`. Its prior CSV said no outcomes were recovered. The corrected [published analysis](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.md) and [eight-row extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.key.csv) recover `Ran 311 tests in 44.558s` at original line 7 and `OK` at line 9, three bounded-model summaries and a libbpf header warning. Those are recorded October 7 host diagnostics; no guest or stock admission is established. The archive was retained at that reading and no new execution occurred. The later [absent-raw refresh](refresh-overwrote-published-observations.md) replaced its live extract; these immutable links preserve the actual recovery evidence.

A separate retained-data check found the opposite case: the standalone October 9 [locked-bit execution log](../history/data/p-locked-bits-global-kvm-20261009-execution.log.md), [locked-logical log](../history/data/p-locked-logical-kvm-20261009-execution.log.md), [module-write log](../history/data/p-module-writes-kvm-20261009-execution.log.md) and [alignment/atomic log](../history/data/p-source-local-align-atomic-kvm-20261009-execution.log.md) are physically empty. Their linked CSVs record that observation. Here there is no omitted text to extract, and the filenames establish no execution result. Publication of that fact permits raw retirement under the existing evidence rule; it does not supply missing guest evidence.

## Root cause

A later 2026-10-10 repair, [d46a365f](https://github.com/eunomia-bpf/ebpfos/commit/d46a365f), changes the generic [reader](../../scripts/results-records.py) to recognize exact standalone unittest `Ran … tests in …s` and `OK` lines. The [wait-caller reread](../history/data/m2-wait-callers-20261007.tar.gz.md) keeps the earlier 13-test/one-failure suite distinct from the later 19-test passing suite; the 311-test retained log supplies another control. An instruction trace merely containing `OK` stays excluded. This later repair is broader than `3a338c64`'s record-only recovery and still establishes no stock admission or new execution. The wait-caller extract's separate cap limitation remains.

The selected-text extract omitted recognizable unittest/model completion lines. The correction's exact raw member and line numbers establish the omission. Its [commit](https://github.com/eunomia-bpf/ebpfos/commit/3a338c64) changes data records, not the generic reader, so a universal parser repair is not claimed. Inference: relying solely on the absence of selected observations can confuse unrecognized output with an empty run.

## Options and trade-offs

Keeping an explicit unresolved extract is honest but leaves available evidence unread. Inferring success from a filename or archive presence fabricates evidence. Rereading retained raw recovers the original fields with small analysis effort and eight compact records; it does not reconstruct missing commands or tool identities. Adding a generic recognized-summary rule could prevent recurrence, but needs failure/partial-run controls and is not established by this commit. All choices leave Linux fidelity, stock acceptance and runtime cost unchanged. Distinguishing host models from execution/proof fits [Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

The later generic summary selection lives in [results-records.py](../../scripts/results-records.py); compact rereads retain original member/line coordinates and actual earlier failures. [Capped late-member omission](extract-cap-hides-later-members.md) is a separate coverage problem, not a host-verdict meaning.

The cited retained-data analysis owns this repair; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest scope and raw retention. The 1,061 event, 17 interleaving and 5,138 reference states are bounded model summaries, not proofs or KVM observations. Unknown invocation/image identity remains unknown.

## Notice it early

Spot-check a retained log's final summary when extraction says no outcomes. Recover counts, elapsed time, success/failure and diagnostic warnings with original coordinates. Check whether an omitted summary is host unittest output, a bounded model or actual guest evidence before assigning any execution credit.

## Related lessons

[Outcome-column selection](result-outcome-column-selection.md), [header recognition](headerless-result-tables.md), [finite switching models](switching-proof-scope.md), [publication before deletion](raw-retention-before-data-publication.md).

## Follow-up: inventory output labeled as an invocation

The [per-CPU capacity record](../history/data/m2-percpu-capacity-round-20261007.tar.gz.md) called a selected source-recheck row an invocation/tool observation. Reading the retained `source-recheck/command-2.log` gives only `static_key_false\t4` and `arch_hybrid_cpu_scale\t16`: symbol/count inventory output. The adjacent key CSV preserves those observations; the analysis now labels their actual scope. A command-like filename does not make its output a command. This is a record-only correction, with no recovered tool identity or new execution, and no generic reader repair is claimed.

The [tagged-source record](../history/data/m2-tagged-source-join-20261007.tar.gz.md) repeated this labeling error: its saved `source-btf-recheck/command-2.log` contains only `folio`, `anon_vma` and `address_space` size rows. The key CSV retains their values; the description is corrected without inventing an invocation or rerunning the control.

The growing [fragment-ABI run](../history/data/v-fragment-abi-20261010.md) later supplied JSON summaries inside `.log` files. The reader's word selection missed their `host_pairs`, `paired_cases`, `differences` and `stock_admission_claim` keys. The 2026-10-10 correction recognizes those observed summary keys and retains scalar JSON fields with original log coordinates. The adjacent CSV preserves the earlier host assertion and incomplete BPF guest attempt alongside later host controls and the native-ABI differential summary. A native differential result and an explicit false stock-admission claim keep their original scope; this reread ran no compiler or guest.
