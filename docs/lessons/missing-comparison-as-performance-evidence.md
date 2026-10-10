# An unavailable comparison was treated as an overhead result

Failure to construct a feature-equivalent comparison leaves a measurement incomplete. It supplies no latency or resource result for that comparison and cannot establish that the proposed implementation is faster.

## What happened

The 2026-07-14 [consistency review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0004-20260714T161834-0700/iter-refine-writing-20260714T162746-0700/round-5-consistency.md) found RQ2 wording treating inability to build a feature-equivalent FUSE row as overhead evidence. It changed that interpretation to a methodology gap. The [July 14 source-lifecycle result review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/build-and-evaluate/step-0003-20260714T154705-0700/01-experiment-gate/experiment-001-agent-workspace/2026-07-14-source-lifecycle-result-review.md) further kept passing reduced FUSE/namei rows supporting-only because measurements covered stat/readdir rather than the complete planned operation set. Raw results/experiments/agent-workspace-matrix/20260715T003201Z-a12b8555/ contained 724 rows and zero failed cases; that did not complete the comparison.

## Root cause

The reporting contract confused missing engineering/measurement work with an observed runtime disadvantage. The reviewer identifies that interpretation directly.

## Options and trade-offs

Completing both arms costs implementation and run time but supplies comparable behavior. Reporting the measured subset can be useful if its coverage is explicit. Giving the baseline weaker behavior or counting its build failure as slow changes the question and cannot support Linux fidelity or speed. Stock admission is a separate property of the actual compiled program; neither baseline availability nor a PDF build supplies it. Today’s performance target compares the same Linux source and conditions, so an unavailable native or compiled arm likewise leaves its result open.

## Decision and rule location

The historical wording was corrected and the incomplete result retained. [Design Performance and Measurement](../design.md) owns matched comparisons; [AGENTS.md Execution evidence](../../AGENTS.md) owns unexecuted limitations. The reporting error was repaired; end-state performance remains open.

## Notice it early

Check that both arms actually reached and passed the same operation and error oracle before interpreting cost. Mark build, setup, skipped operations and missing measurements explicitly, even when other cells pass.
