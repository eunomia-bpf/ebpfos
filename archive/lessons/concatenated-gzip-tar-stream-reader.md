# A sequential tar reader stopped at concatenated gzip members

An archive can decode correctly through one reader and fail through another reader that handles compressed member boundaries differently. A failed evidence readback cannot be treated as an empty verdict set, a verifier failure or a successful completed audit.

## What happened

On 2026-10-10 [883d2b1d8](https://github.com/eunomia-bpf/ebpfos/commit/883d2b1d8b4341eda6473a619844d6d1a228a382) published the [ready-object checkpoint and CSV](../history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md). After 9,670 exact-object verdict reuses, its first independent audit stopped with `tarfile.ReadError: unexpected end of data` while Python `r|gz` read a concatenated-gzip cached tar. Raw `results/wk-20261010T132432Z/ready-stock-checkpoint/` retains the failed audit source/console and corrected audit. Opening `gzip.GzipFile` and handing its decoded stream to tar mode `r|` read all 29,295 members and 9,765 verdict triplets in 94.368777 seconds, matching original cache bytes and named outcomes. No compiler or KVM call was added by the audit.

The retained three-member diagnostic reproduced the `r|gz` failure in 114.741284 seconds; ordinary `r:gz` and `gzip.GzipFile+r|` recovered identical first-triplet names, sizes and bytes in 0.007372/0.000936 seconds. These small readback clocks are distinct from the full successful audit and the checkpoint's 162.755055-second partial control. [The report](../history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md) retains each scope separately.

P's [completed `175901` readback/CSV](../../experiments/p-asm-files/wk-readback-175901-20261011.md)
repeats this trap: `r|gz` raises `unexpected end of data` on the eight-receipt
cached archive. `gzip.open` plus tar `r|` reads it correctly, and all 58 selected
triplets reproduce the completed WK verdicts. Cached IDs must also be removed
before mapping pending IDs to numeric guest batches; the initial mapping missed
`copy_to_nontemporal` at a batch boundary. Compile/preparation failures have no
load-stage field, while real libbpf failures may have stage `open`; select actual
measurement IDs from the saved load inventory. Failed reader sources/logs and
the corrected result remain in `results/p-wk-175901-20261011.tar.gz`. No new
compiler or KVM call, body loss or compiler rule follows from these reader errors.

## Root cause

The concatenated gzip archive needed decoding across compressed-member boundaries before sequential tar interpretation. The failed `r|gz` adapter did not complete that task; the corrected two-layer reader did. This is the observed reader distinction, not evidence that archived tar members or cached verdicts were corrupted. The writer, ordinary production reader, object keys and original stock verdicts remained unchanged in [the checkpoint](../history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md).

## Options and trade-offs

Ordinary `r:gz` reads the diagnostic correctly but random-access use can repeat decompression. Separating concatenated-gzip decoding from sequential tar reading preserves in-place review and bounds decoded records without copying canonical inputs. Repacking as one gzip stream could suit more readers but repeats compression and changes archive bytes unnecessarily. Loading the whole decoded archive would cost memory at the project's measured sizes. These are host evidence costs; Linux source fidelity, stock verifier semantics and runtime performance are unchanged. [Design P9 and Measurement](../../docs/design.md) supports honest exact-result reuse and complete named outcomes, rather than treating a reporting repair as compiler progress.

## Decision and rule location

The corrected offline audit source is retained under the checkpoint's raw path and documented in its [analysis](../history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md). [WK cache writing](../../tools/eval/whole_image/cache.py) retains the separate compressed-record reuse decision. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence publication; no new safety check or verifier rule is added.

## Notice it early

Exercise the actual sequential reader across multiple compressed members. Require all expected named triplets and compare original payloads; success on the first member or with a different reader does not establish a full audit. Retain exceptions as readback failures with their actual elapsed times.

## Related lessons

[Repeated cached-log compression](cached-log-recompression.md), [text wrapper on tar streams](streaming-tar-text-wrapper.md), [exact offline reuse](offline-cache-validity.md), [partial stock cohorts](partial-stock-cohort-scope.md).

## Named scheduler producer readback, October16

The [80-function first-call readback](../history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-121809/native-pointee-analysis.md) recurs on the current packed cached carrier: tar`r|gz` stops with `unexpected end of data` after its first gzip member. `gzip.open` plus tar`r|` recovers all requested primary witnesses and80 named body slices without changing receipts. Supplemental `4130.log-8388608.verifier` is a capacity diagnostic, not decimal primary load ID4130; skip it for the primary triplet map while preserving raw. Both failed readers and corrected extraction remain under `results/wk-current-native-exports-20261016T135856Z/native-pointee-gap-readback/`. No new KVM/compiler call, verdict movement or corruption claim follows.


P's [October18 native-boundary triage/CSVs](../experiments/p-asm-files/variadic-bulk-20261018/analysis.md) repeats the cached-carrier trap:tar r|gz fails after the first member;the same archive through r:gz completes. The corrected diagnostic reads1,363 UNKNOWN-size/pointee witnesses and keeps relative compiled-call targets distinct from named native calls. Reader controls retain both outcomes;no new KVM verdict or corrupted-data claim follows.
