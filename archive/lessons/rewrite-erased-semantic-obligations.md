# A rewrite removed required semantic observations

A clearer or shorter document can lose a required behavior or measurement while still retaining its research question and compiling successfully. Preserving the heading does not preserve the obligation it previously contained.

## What happened

The 2026-07-14 [meaning-preservation audit](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0004-20260714T161834-0700/iter-refine-writing-20260714T162746-0700/round-11-meaning-preservation.md) compared the rewritten paper with its entry text and found that the Agent workspace row had lost whiteout behavior and the boundary row had lost privileged code surface and policy code size. It restored whiteout/hide effects, symlink metadata, lookup/readdir coherence and branch-visible state, plus the missing boundary measurements. A focused confirmation found these restored without broadening the prototype beyond registered directory targets. The earlier [July 12 review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/2026-07-12-iter-refine-writing-round-8-terminology-claim-tone.md) separately established that the then-current PASS/REDIRECT ABI did not implement hide; restoring a stated workload requirement did not make it an executed action.

The [July 15 follow-up](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0005-20260714T174151-0700/iter-refine-writing-20260714T174151-0700/round-11-meaning-preservation.md) found the same loss in another rewrite: hardware/filesystem settings, run count, warmup, confidence intervals, cache-hot/cold rules, operation-weighted metrics, matched action mix and pass-through/action-specific overhead had disappeared. It also restored page-cache responsibility and repeated code-surface omissions. The confirmation review reported the identified losses repaired. This is repeated evidence for preserving specific obligations, not a requirement to retain redundant wording or an assertion that the promised measurements had run.

## Root cause

The rewrite preserved broad labels but dropped specific observations. This is directly established by the before/after review, independently of the PDF build.

## Options and trade-offs

Keeping every sentence avoids accidental omission but duplicates and obscures the design. Consolidating equivalent requirements costs review effort and can improve clarity if each original semantic obligation survives. Removing a requirement intentionally changes coverage and needs an explicit rationale; silently losing it changes the claimed Linux behavior. Stock admission cannot establish a whiteout oracle or privileged-code accounting. No performance result follows from restoration; today’s source differential checks similarly need outputs, errors and effects rather than just a passing label.

## Decision and rule location

The paper restored the lost details. [Design Measurement and correctness targets](../../docs/design.md) owns present behavior and measurements; [AGENTS.md Rule hygiene](../../AGENTS.md) requires one owner for each rule. The historical losses were corrected; the retired paper’s evidence program is not today’s product completion.

## Notice it early

Compare the actual behaviors and observations before and after a rewrite. Check absence/error behavior, state transitions and resource responsibilities as well as successful outputs; record deliberate scope changes explicitly.
