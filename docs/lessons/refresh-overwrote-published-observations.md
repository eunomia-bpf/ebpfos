# Refreshing absent raw replaced published observations

A report refresh can find no raw archive because its earlier analysis and CSV were already published before retirement. Replacing those records with a new absence marker loses accessible observations and can falsely say the raw was reread. Raw availability now and the evidence previously recovered are different facts. [Observed refresh](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## What happened

On 2026-10-10 at 05:18 UTC, [3a338c64](https://github.com/eunomia-bpf/ebpfos/commit/3a338c64a0d6644cfed92e0522851b5ab45f817c) published recovered host-test summaries and removal-reference records. The [host extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.key.csv) records 311 tests, 44.558 seconds, OK, bounded models and a warning. The [removal analysis](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.md) and [extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.key.csv) retain thirteen consumer/removed-producer pairs and original scope. These are saved observations, not new execution.

After recorded raw retirement, [8509c584](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a) refreshed forty entries at 07:12 UTC. Both named `.key.csv` paths were deleted and their numbered replacements contain one `raw absent at inspection; no output reconstructed` record. The rewritten analyses nevertheless say the retained raw was streamed again and preserve no recovered key fields. The [frozen host replacement](https://github.com/eunomia-bpf/ebpfos/blob/8509c584/docs/history/data/u-kfifo-final-host-tests-20261007.tar.gz.001.csv), [removal replacement](https://github.com/eunomia-bpf/ebpfos/blob/8509c584/docs/history/data/u-native-replay-removal-20261007.tar.gz.001.csv) and [host analysis diff](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a) establish this regression. The host's preceding analysis explicitly records retirement after push `98bb4e37`; no lost raw read is claimed here.

The LS link check later found three stale `.key.csv` references. Two pointed to these absent-raw replacements; the third was a changed AVX extract layout. LS now cites the exact earlier published records where its claims were established, preserving dates and original limits. The surrounding data lane's live analyses remain a separate repair scope. [Host-summary lesson](host-test-summary-extraction.md), [header lesson](headerless-result-tables.md), [capped-member lesson](extract-cap-hides-later-members.md).

A later retained-raw refresh, [8116d85a](https://github.com/eunomia-bpf/ebpfos/commit/8116d85ae), deleted `experiments/m2-busybox-set/CORE-035509.csv` and both `STATUS-035509` CSVs while CORE and STATUS still linked them. The reader removed old extract paths whenever they were absent from its replacement set, without preserving report-owned extracts. M2 restored their exact preceding committed bytes while joining the next completed WK run. Refreshing data records must preserve those still-referenced observations or migrate their consumers together; a generic numbered extract does not replace the common-core member list and named admission/closure changes. The raw archive was available in this case, so it is distinct from an absent-raw reread.

## Root cause

The replacement CSVs establish that no raw target was read. Inference: refresh treated current extraction output as a complete replacement for earlier evidence without distinguishing already retired input from a failed or newly inspected run. Reused prose then described a reread that its own absence record contradicts. [Replacement commit](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## Options and trade-offs

Replacing every record from the latest reader is simple and erases these recovered facts. Keeping raw forever permits rereads but conflicts with shared-disk pressure and is unnecessary once analysis/key data are pushed. Preserving the published extract and adding current availability separately costs small reporting work, retains actual evidence and permits normal retirement. Immutable Git links immediately repair historical claims without copying raw or overwriting another lane's work; they do not repair the live data index or reconstruct missing output. No option changes Linux semantics, stock acceptance or runtime performance. Accurate saved verdicts and diagnostics support [Design Measurement](../design.md); host summaries remain host evidence, not proofs or guest results.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns publication before deletion and honest execution claims. The current [result reader](../../scripts/results-records.py) and refresh orchestration own availability/extraction distinctions; this lesson adds no duplicate gate. LS repairs only its citations to resolving historical records. The live record refresh must retain previously published observations when raw is absent and must not label an absence-marker inspection as streaming the archive. This is an observed reporting defect, with no new compiler or guest run. [Review and retained check](../history/2026-10-10-lessons-register-and-cycle-followup.md).

## Notice it early

Before refreshing, compare the proposed analysis/CSV with the published record. If the new record says raw absent while the old one has member/line observations and a retirement note, preserve the observations and update availability separately. Check whether old lesson links still resolve and support their specific claim; a resolving numbered replacement can contain less evidence than the deleted file. [Actual old/new records](https://github.com/eunomia-bpf/ebpfos/commit/8509c58489d1e1c9c6ed59c6710eac87e385dd0a).

## Related lessons

[Publication before raw deletion](raw-retention-before-data-publication.md), [host-summary extraction](host-test-summary-extraction.md), [header recovery](headerless-result-tables.md), [capped member selection](extract-cap-hides-later-members.md), [shared index lost entries](shared-document-rewrite-lost-entries.md).
