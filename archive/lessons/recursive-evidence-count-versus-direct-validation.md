# Recursive evidence counts escaped direct-boot validation

A validator can count recursively discovered files while checking only direct boot directories. Evidence outside the checked boundary can then satisfy a required count without receiving the corresponding checks.

## What happened

The July 28 [multi-boot review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-unified-multi-boot-contract-review.md) found one direct boot plus nested boot.json and observations.jsonl could satisfy counts although only boots/* was validated. Repair 1 required exactly the declared direct directories. Review 2 found additional nested evidence still silently ignored beside a complete direct matrix; repair 2 reserved those filenames for the direct boundary and added negative fixtures. The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-unified-multi-boot-contract-implementation.md) then passed a two-boot Agent KVM preflight. These escaped layouts were host fixtures, not evidence that an actual incomplete guest matrix was published as complete.

## Root cause

The discovery, count and validation traversals described different sets of files. Hidden/direct entries and deeper files were not handled consistently.

## Options and trade-offs

Use one explicit boot set for counts and per-boot checks, with small orchestration effort. Recursive layouts can also work if each discovered boot is independently validated and the suite defines that layout. Rejecting ambiguous reserved evidence catches this observed bug; blanket bans on unrelated directories add no safety property. No arrangement of evidence files proves stock admission or Linux behavior beyond the actual raw run. Today’s measurement must retain the same observation population through discovery, validation and analysis.

## Decision and rule location

The historical shared boot boundary and negative fixtures were repaired. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own accurate matrix scope.

## Notice it early

Move one required file beneath the checked depth, then add extra nested evidence beside a complete matrix. Ensure both discovery and validation report the same boot set.

The [P INTEGER-record receipt discovery/CSV](../../experiments/p-asm-files/integer-record-entry-20261019/pipeline-discovery.csv)
found the converse on 2026-10-19: 20 validated named bindings were stored under
`after-live/`, outside WK’s literal `*/**/live/functions.csv` discovery glob.
Moving the same complete receipt family to the framework’s `live/` namespace
makes scoped discovery and validation agree: 20 names, 100 entry-byte checks,
including both newly linked reciprocal-value functions. No new KVM, execution
witness or timing claim follows from this table move. Check the shared
discovery path as well as the collector; avoid a lane-specific table namespace.
