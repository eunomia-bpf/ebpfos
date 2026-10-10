# A reused counter mislabeled the planner summary

A summary label does not establish what its values count. A reused local variable can print a different measurement while the separately written table remains correct.

## What happened

The retained `results/p-planner-20261001.tar.gz` has a `plan.log` summary whose printed `taxonomy` maps source filenames to numbers. The reporting reader had retained an explicit single-line size limit instead of this summary. The [recovered analysis](../history/data/p-planner-20261001.tar.gz.md) and [CSV](../history/data/p-planner-20261001.tar.gz.diagnostics.csv) preserve the planner fields and the complete printed counter with its original source-line coordinate.

Every printed filename and value agrees with [the composition table at b34cf83fc](https://github.com/eunomia-bpf/ebpfos/blob/b34cf83fc/experiments/p-planner/composition.tsv). These values count proposed composition edges by consumer source, not coverage failure reasons. This comparison read the archive sequentially and the committed table in memory; no compiler or guest was rerun.

## Root cause

The historical `plan.py` first assigns coverage reasons to `counts` and writes `taxonomy.tsv`. It later replaces `counts` with composition edges grouped by consumer, writes `composition.tsv`, then prints that variable under the `taxonomy` label. [1f970917c](https://github.com/eunomia-bpf/ebpfos/commit/1f970917c52379cf37f56e68ae8c7b9fd1a1846e) repaired the writer on October 1 by separating `reasons` and `edge_counts`. The retained log carries the older counter behavior; its values must keep their actual meaning.

The same print statement emits `certified subset 0` as a constant. It is a historical planner statement, not a computed certification result or evidence of stock admission. Proposed edges relied on LLVM signature matching with BTF validation still unchecked.

## Options and trade-offs

Keeping the explicit reader limit preserves honest coverage but leaves this small measurement unrecovered. Copying the entire long line into a CSV would keep its misleading label. Splitting the actual fields into a small CSV preserves the printed data while the analysis explains the counter's meaning. The historical writer was already repaired; no product rule or new admission check is needed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns analysis and extract publication before raw retirement. The historical native-import planner is retired under [the current design](../design.md#not-part-of-the-design). This reporting recovery supplies no current compilation, verifier or execution gain.

## Notice it early

Trace each displayed counter to its producer and compare it with the corresponding emitted table. Distinguish planned work, proposed edges and executed outcomes. A misleading summary does not invalidate the correctly written table or authorize replacing a recorded failure with success.

Related: [bounded log extraction](bounded-log-previews.md), [shadowed generator variables](generator-variable-shadowing.md), [planned work reported as completed](planned-counts-reported-as-completed-work.md).
