# Workload fixture IDs split or shared a result directory

A workload ID was used both as a shell-loop item and as a result-path component. Space-joining IDs changed one declared workload into several invocations, while duplicate IDs directed repeated invocations into one directory. That obscured which test produced the evidence before any compiler or guest verdict could be assessed. [September 25 repair](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e853982374a9ab48ac09b240668447d7a).

## What happened

The [October 12 immediate-store retry/CSV](../../experiments/p-asm-files/immediate-stores-20261012.md)
reused a scratch native build-log path and overwrote its first host build log.
The first native serial output and BPF verifier failure remain intact; the
first native source was reconstructed and matches its retained command's
SHA256. The missing host log is explicitly unavailable, not reconstructed.
Retry build output and initial/final identities now have separate names under
`results/p-immediate-stores-20261012.tar.gz`. Preserve each attempt's output
before starting a retry, even when the build directory is reused in place.

On September 25 at 00:09 UTC, [3360cf4e](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e853982374a9ab48ac09b240668447d7a) reports that run-kvm-test-busybox joined fixture IDs with spaces and word-split them. A whitespace ID produced several bogus workloads; a duplicate ran the same workload twice into one result directory. The commit identifies no retained failed guest run or overwritten raw file, so actual data loss is not established here. This is the compiler workload runner, separate from the retired external application surveys summarized in [historical workloads](historical-workload-oracles.md).

The full patch requires nonempty string IDs without whitespace or a leading dash, checks uniqueness and emits one ID per line. Its fixture tries `busybox echo`, two `busybox-echo` records and an empty ID; each must refuse without invoking the stub stage or emitting workload PASS. These are host orchestration controls, not compiler execution or KVM results. The same commit separately repairs workload mode and verdict selection, recorded in [publication/workload observations](publication-workload-oracle.md).

## Root cause

The producer's string list and the shell consumer's whitespace tokenization had different record boundaries. Duplicate path names also made the declared list-to-result mapping nonunique. The patch validates the actual naming uses before launch instead of trusting a fixture's artifact label. [Complete producer/consumer and fixture correction](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e853982374a9ab48ac09b240668447d7a).

## Options and trade-offs

Restricting names and requiring uniqueness is inexpensive and avoids both observed failures while retaining one result directory per declared workload. Preserving arbitrary names requires a record-safe transport and separately assigned output names, with more orchestration and migration effort. Accepting duplicates would require explicitly distinct attempt directories rather than merging observations. Silently sanitizing IDs can create new collisions. These choices change no Linux effects or stock verifier rule; correct run grouping is necessary for honest source and performance comparisons, not itself evidence of either. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e853982374a9ab48ac09b240668447d7a), [Design Measurement](../../docs/design.md).

## Decision and rule location

September 25 adopted restricted unique IDs and line-separated emission in the historical runner. The recorded shapes were repaired; no general arbitrary-path safety claim follows. Today's [AGENTS.md Execution evidence](../../AGENTS.md) owns attributable run output and useful checks. This validation addresses a concrete record/path bug and does not add a product identity gate or resolve the open compiled BusyBox milestone. [Historical implementation](https://github.com/eunomia-bpf/ebpfos/blob/3360cf4e853982374a9ab48ac09b240668447d7a/scripts/run-kvm-test-busybox.sh).

## Notice it early

Compare the original fixture record count and IDs with the invocations and output paths the actual runner will produce. Exercise whitespace, empty and duplicate IDs before any guest starts, and check refusal rather than an empty passing matrix. The [retained fixture](https://github.com/eunomia-bpf/ebpfos/blob/3360cf4e853982374a9ab48ac09b240668447d7a/tests/kvm-test-busybox/check.sh) checks those malformed shapes with a stage stub; a real workload verdict still needs its guest oracle.

## Two owner loads shared a verifier-log name, October 13

The [RT owner-abort analysis/CSVs](../archive/experiments/rt-component-runtime/owner-abort-analysis.md)
loads a rejected candidate and its fresh retry in the same trial and version
slot. Both wrote `owner-code-<trial>-<slot>-verifier.log`. The first primary
native/eBPF pair completed correctly, with seventeen distinct program IDs and
matching state histories, but retained only nine owner load logs per guest.
Eight earlier admission logs were overwritten and remain unavailable; later
success logs do not reconstruct them. Raw:
`results/rt-owner-abort-20261013-01/`.

The filename now includes the loaded reference's non-repeating handle. The
corrected pair is `results/rt-owner-abort-20261013-02/`; its extractor compares
the complete earlier/final histories and checks a separate retained log for
each loaded program. This repeats the existing result-path collision trap.
It changes diagnostic output naming, not publication policy, verification or
an ordinary call path. Both compressed raw roots remain retained.

## Launcher files occupied the guest workspace, October 14

The [prepared-batch setup failure/CSV](../history/wk-runs/wk-busybox-prepared-20261014T103027Z/analysis.md)
uses one run name for a launcher's controller/log directory and the verifier
helper's fresh guest workspace. The launcher creates it first; the helper
then raises `FileExistsError` before writing its pending analysis or starting
KVM. The partially allocated raw root contains no verdict. Its controller,
traceback and zero-execution extract are retained rather than discarded.
The retry places launcher files in a distinct `-control` directory, leaving
guest-workspace allocation to the helper. This fixes naming ownership without
relaxing the fresh-run check or changing any compiled body, verifier rule or
limit. A directory's presence is neither a completed guest nor permission to
overwrite its existing contents.

## Repeated scoped-load transport name, October 14

The [tagged-record read pair/CSV](../archive/experiments/sc-static-calls/TAGGED-RECORD-READS-20261014.md)
reuses one guest-output name for its initial two-control load and final five
loads. The first control transports are overwritten and unavailable; only
final five triplets receive execution credit. The replay script now adds an
invocation timestamp to its guest/output name. Actual executed script,
initial host receipts, final complete transport and the explicit credit
exclusion remain in `results/sc-described-pointer-reads-20261014/`.


The October15 [scheduler native-context fallback](../experiments/proto/archive/native-abi/sched-native-context-subset/analysis.md) reused the fixed context-guest/fs work path for its second control. mkdir refused before KVM, preserving the earlier guest. Keep a distinct outer work directory per attempt even when the inner output label stays constant. The stopped attempt remains native-context-02 in results/proto-sched-native-context-subset-20261015-01/; later positive/negative guests use independent work roots.

The October27 [RT pidfd/public-data follow-up and attempts CSV](../archive/experiments/rt-linking/pidfs-data-20261027/analysis.md)
repeats that fresh-workspace collision after strengthening a successful client:
the second pidfd_open now occurs after clearing selection. Reusing the earlier
library guest work root raises FileExistsError in fs directory creation before
KVM. The stopped attempt stays in results/rt-public-definitions-20261027-06/;
fresh library and command work roots pass their complete native comparisons
in -09/ and -10/. Initial weaker-scope pairs remain separately in -04/ and
-05/. Keep the work namespace distinct per attempt; overwriting a previous
successful guest is neither needed nor authorized by a new output name.

The same October27 publication catches a basename collision in its owned
patch dictionary: runtime/README.md and tests/inode-views/README.md both map
to README.md.pidfs.patch. The latter overwrites the former, so the first
commit includes the test README but leaves the runtime paragraph uncommitted.
A post-commit path check finds it before this lane pushes. Key patches by
their complete relative paths; publish the missing paragraph and this record
in a following commit without rewriting shared history. Original scripts,
the missing-file diff and corrected producer remain in the experiment's
results/rt-public-definitions-20261027-08/. Code, CSV observations and KVM
outcomes are unchanged; no guest rerun is needed for this documentation fix.

The [October27 V scheduler report-path repair/CSV](../../experiments/v-linking/scheduler-execution-20261027/analysis.md) repeats the output-directory collision in a copied scratch extractor. Replacing its raw run path did not replace the separately spelled experiment path, so seventeen earlier committed CSVs were overwritten and two new tables appeared in the old directory. Finalization then refused the missing current class table before any commit. The mistaken outputs and script remain in results/v-scheduler-execution-20261027/misdirected-extract/ and its adjacent files. Restore only the affected old tables from their committed bytes, save and retire the two owned unintended files, then regenerate into the actual current experiment directory. The old tracked directory compares clean and all current CSV widths/limits/readbacks pass. Raw KVM output was untouched; no guest, compiler or verifier rerun is credited to this report repair.
