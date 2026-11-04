# A directory error was mistaken for an absent entry

A failed directory read cannot establish that a policy hid a particular entry. A boolean listing helper can turn an opendir failure into an apparently successful negative oracle.

## What happened

The July 29 [application-file-sharing plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-application-file-sharing-rq1-formal-plan-review.md) found this defect in the old helper. The repaired controller recorded opendir, complete readdir and closedir status separately from document_listed. The [formal result](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-application-file-sharing-rq1-formal01-result-review.md) retained 12 hidden states with successful enumeration and no document entry across three KVM boots. Raw: results/experiments/application-file-sharing-rq1/20260729T1824Z-w1-formal01/. The review reports a code defect, not a demonstrated earlier guest opendir error accepted as a passing state.

## Root cause

The helper represented both enumeration failure and successful absence with the same false result, losing the producer’s error channel.

## Options and trade-offs

Separate enumeration status and membership preserve Linux errno and namespace observations at small controller effort. A single boolean is simpler but cannot distinguish absence from failure. Retrying transient errors can diagnose infrastructure but cannot count failed enumeration as proof of hiding. Stock admission does not prove the oracle’s logical meaning; the historical visibility result also does not prove general access control. Today’s native differential oracle must preserve the same distinctions.

## Decision and rule location

The historical runner records all directory errors and requires successful hidden-state enumeration. [Design Measurement](../../docs/design.md), [AGENTS.md Execution evidence](../../AGENTS.md) and [directory hiding versus access control](directory-hiding-versus-access-control.md) own the claim boundary.

## Notice it early

Provide an inaccessible or nonexistent parent directory and require an enumeration failure, then use an accessible directory without the entry to exercise actual absence.
