# Several documents appeared to own the current claims

Keeping old plans and drafts at active entry points can leave several incompatible descriptions of the project looking authoritative, even when routing comments point to the newest one.

## What happened

The July 2 [layout convergence](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-skill-layout-final-convergence.md) and [draft compression](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-skill-layout-paper-draft-compression.md) replaced old claim-bearing bodies with routing stubs. The July 12 [cleanup audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-12-active-routing-cleanup-completion-audit.md) then archived the active OSDI experiment plan; its [retained record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-12-archived-osdi-evaluation-plan.md) says the detailed old plan made multiple files appear to own claims. The July 13 [Make alignment](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-build-evaluate-make-control-plane-alignment.md) found the same ambiguity in executable target routing. This was document/control-plane convergence, not an execution result.

The earlier [June 15 overall review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-osdi-subagent-review-volta.md) already found obsolete phase1 design/experiment documents looking current and added historical banners. The [paper logic review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-paper-logic-review-revision.md) also found evaluation prose reading like completed results and a static-table insufficiency assertion contradicted by the passing sampled comparator. The repair distinguished planned evaluation from current functional witnesses, defined claim IDs, and kept the overall experiment unfinished. These were documented claim/routing repairs, not new executions; a scoped acceptance of wording did not establish project completion.

The [July 8 explanation with July 10 correction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/20-通俗解释-FaaS与三重点与BranchFS与agent定位.md) exposes drift even inside one document: the detailed section withdraws per-thread mount-view impossibility, but the final paragraph still lists it as a structural capability gap. The later [review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md) repeats some corrected and some absolute formulations. These contradictions do not supply competing execution results; they show that appending a correction did not update every summary derived from the rejected premise. The [thread-mount lesson](thread-mount-view-impossibility.md) owns the underlying OS error; this record owns the stale explanatory copies. Correcting summaries while retaining clearly dated earlier arguments costs editing effort and avoids turning old review predictions into current design rules.

The July 25–27 source history supplies a concrete stale command. [0f6b7313](https://github.com/eunomia-bpf/ebpfos/commit/0f6b731305d1caebfa6d82fc056143ab1da1e97b) deletes `phase1-legacy-diagnostics` and its flag wiring, but the [whole July 26 implementation page](https://github.com/eunomia-bpf/ebpfos/blob/cd2461d1198a07bff086af89e928fbadd0fd0c0f/docs/implementation.md) still recommends that command in its current control-plane list. [355e03e4](https://github.com/eunomia-bpf/ebpfos/commit/355e03e4f03e2c69da6bf1dac174db6b286e1367), July 27, finally removes that recommendation and aligns the listed commands with the preceding [formal-suite catalog change](https://github.com/eunomia-bpf/ebpfos/commit/cc8415da71dcd5773272e7a5628b2845b7af90d5). This is an inspected document/build-graph mismatch; no run of the deleted target or resulting lost work is recorded here. Inference: updating the executable entry point did not update every current instruction that named it. The historical [design](https://github.com/eunomia-bpf/ebpfos/blob/cd2461d1198a07bff086af89e928fbadd0fd0c0f/docs/design.md) still describes a native VFS policy hook, so its successful suite routing cannot establish today's all-eBPF compiler architecture.

## Root cause

Old detailed content remained discoverable in current paths after the direction changed. The archived plan explicitly identifies competing claim ownership; inference: a pointer alone could not counter the authority implied by the full old body.

## Options and trade-offs

One current owner with links to dated history reduces drift at modest editing effort. Duplicating the full design across plans, paper and trackers improves local reading but increases maintenance and contradiction risk. Deleting history loses useful failure evidence; retaining it with a historical boundary preserves it. Current source fidelity and stock verifier requirements belong in the active design, not retired manual-provider documents. This organization supplies no performance evidence.

## Decision and rule location

The historical routing was consolidated. [AGENTS.md Rule hygiene](../../AGENTS.md) owns single rule placement: current design, current implementation work, operator quotes and history have separate roles. This lesson adds no competing rule owner.

## Notice it early

Follow the entry points a new contributor would read or execute. When two pages prescribe different present behavior, keep one current prescription and link the other as dated history.
