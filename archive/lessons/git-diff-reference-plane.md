# A reproducibility check compared against the staging index

A report check intended to compare regenerated output with committed evidence instead compared the working tree with the staging index. Staging could therefore hide committed drift or create a misleading difference, even though no compiler behavior had changed.

## What happened

On 2026-10-03 [c9cbc761](https://github.com/eunomia-bpf/ebpfos/commit/c9cbc761) records both failures: a staged change to a frozen assembly deliverable hid drift from the committed version, and a staged copy of a regenerated file produced false drift. The repair changed the sixteen deliverable comparisons from `git diff --quiet -- <path>` to `git diff --quiet HEAD -- <path>`, after regeneration. The retained [assembly status](../history/retired-archive/history/retired-experiments/a-asm/STATUS.md) states the intended committed baseline. The separate [producer-order problem](checking-reports-before-generation.md) explains why the comparison must also follow regeneration. No KVM or verifier outcome is claimed for this host repair.

## Root cause

Git's default diff names the index-to-working-tree comparison. The check implicitly treated the index as committed evidence, although it is mutable preparation for someone else's next commit in a shared checkout.

## Options and trade-offs

Comparing with the index is useful when reviewing pending staged changes, but answers a different question from reproducing a committed report. An explicit committed reference tests that intended baseline at negligible additional cost. Clearing the index, resetting files or stashing another workstream's work would destroy or disrupt shared work and is unnecessary. This reporting repair improves evidence accuracy without changing Linux fidelity, verifier semantics or runtime performance; it creates no product admission gate.

## Decision and rule location

The historical check explicitly compared against HEAD. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns explicit-path staging and preservation of concurrent work; [Design measurement](../../docs/design.md) owns honest evidence. The recorded reference-selection defect is **fixed**; each future comparison must still state which revision it measures.

## Notice it early

Read the actual diff arguments and identify both sides. Exercise the report check with a deliberately changed deliverable staged as well as unstaged; staging must not turn committed drift into reproducibility success.
