# Root reads did not test ConfigMap’s permission behavior

Checking file modes while reading as root does not establish that an ordinary consumer can read the selected payload.

## What happened

On 2026-07-29 [fd63add6](https://github.com/eunomia-bpf/ebpfos/commit/fd63add6) records passing guest states rejected by a finalizer expecting root ownership; mapped files belonged to the host directory identity. Review also rejected hard-coded 1000:1000, root consumers, retained supplementary groups and missing cert reads. Raw: `results/experiments/kubernetes-configmap-publication-rq1-preflight/20260729T-kubernetes-configmap-publication-preflight01/`.

## Root cause

The oracle conflated guest command credentials, mapped storage ownership and consumer access credentials.

## Options and trade-offs

Deriving one non-root per-run UID/GID, clearing groups, reading both 0600/0400 payloads and checking all present files preserved the intended permission semantics with small fixture overhead. Hard-coded IDs are cheaper but environment-dependent; root reads bypass the question. No stock-verifier change is involved. P4 requires equivalent credential boundaries, not merely equal outputs.

## Decision and rule location

The historical C/Go consumers and finalizer use the derived identity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope.

## Notice it early

Record effective UID/GID and supplementary groups for the actual reader; test every permission-sensitive payload.

## Related lessons

[nginx mapped guest ownership](nginx-mapped-guest-ownership.md), [benchmark storage backing](benchmark-storage-backing.md).

## Prepared process views need real non-root consumers, 2026-10-16

The [PP delegated-view pair/CSVs](../archive/experiments/pp-process-versions/delegated-analysis.md)
runs actual mapping creation, descriptor import, rebinding and policy calls
with real/effective/saved UID/GID1000, empty capability sets and no supplementary
groups. Root owns preparation; failed root-owner imports and failed view
creation remain distinct from permitted use of prepared file capabilities.
UID1000 is a controlled guest identity, not an inferred host storage owner.

The first passing permission diagnostic used a forked, privilege-dropped
courier with the supervisor's address-space snapshot still present. Source
review caught that making it dumpable would expose that inherited snapshot
to same-UID inspection; no private-memory read was executed. The final
courier closes unrelated descriptors and execs a standalone C program before
dropping privileges and becoming dumpable. It exits before the new policy is
used, while imported file references keep the verified graph alive. Raw
`results/pp-delegated-20261016-{02,03}/` preserves both scopes. Credential
values alone do not establish removal of inherited privileged state.
