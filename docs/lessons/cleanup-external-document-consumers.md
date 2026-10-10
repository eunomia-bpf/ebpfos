# Archiving a document removed a live orchestration input

Document cleanup can break a tool that still expects a canonical path. Moving historical material and removing its active consumer are separate actions.

## What happened

On 2026-07-25 [commit 6a9dc0a5](https://github.com/eunomia-bpf/ebpfos/commit/6a9dc0a5) restored a slim docs/evaluation.md after its previous version was archived: the then-used auto-research-orchestrator expected that path for plans, results and open questions. The fix kept scientific state while excluding retired process/gate machinery and updated STATE.md/paper references. This is a documented orchestration dependency repair, not compiler or KVM evidence.

## Root cause

The cleanup treated the document as unused history while an active orchestration consumer still named it, according to the commit body.

## Options and trade-offs

Keeping an old document wholesale avoids a missing path but preserves obsolete rules. A small canonical state file supports a real consumer without restoring retired gate machinery; removing/changing the consumer can instead complete retirement. Both cost documentation/tooling effort and must respect one-place rule ownership. Linux fidelity, stock admission and runtime performance are unaffected.

## Decision and rule location

[AGENTS.md Rule hygiene](../../AGENTS.md) owns current instructions/TODO/history and [transitional removal](transitional-removal.md) records the same consumer-removal principle. The old evaluation dependency was repaired; it is not a current canonical-rule requirement.

## Notice it early

Search active skills, scripts and links for the exact path before archiving it. Verify the real consumer against the final document layout.
