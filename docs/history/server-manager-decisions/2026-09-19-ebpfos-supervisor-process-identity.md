# eBPFOS supervision: process identity was inferred instead of verified

- Status: mitigated; historical signal attribution remains unresolved.
- Acting operator: the root assistant task supervising eBPFOS.
- Affected scope: existing CLI agent sessions inside the eBPFOS Coder Workspace.
- Detection: 2026-09-19 approximately 13:53 UTC.
- Recovery: original sessions resumed during the same supervision window; BusyBox delivery remains incomplete.

## Facts and timeline

- The operator launched two Sol and two assistant continuations concurrently, then associated PIDs with roles using launch order. Concurrent launch order does not establish a process-to-session mapping.
- Around 13:34 UTC, the operator sent TERM to PID 686198 after seeing a successful terminal record in the pointer lane, without verifying that this PID belonged to that session.
- Around 13:42 UTC, the operator similarly sent TERM to PID 685895 after reading the verifier lane's completed turn. Its command-line session identity was not checked before the signal.
- Subsequent live inspection of `/proc/<pid>/cmdline` proved that PID 697877 belonged to the integration session, contrary to the operator's earlier inferred ordering. This invalidates the process-identification method used for the signals above.
- The LLVM lane recorded tool exit 137, and an integration log stopped without a completed turn. Earlier reports describing unexplained worker failures omitted the possible connection to the operator's signals. The historical PID identities were not retained, so the exact causal attribution cannot now be asserted from these snapshots alone.
- The observed workspace cgroup reported zero OOM and OOM-kill events; this does not establish a spontaneous OOM explanation. Current memory availability also cannot prove what happened earlier.
- Source changes and pushed commits remained present. Original sessions were continued; no checkout, PVC, credential, host, or service was replaced.

## Cause and contributing process failure

Confirmed supervision defect: using parallel-start ordering as identity, then combining one session's terminal log with a possibly different process. A successful result in a log does not prove that an arbitrarily associated PID is safe to terminate.

Possible consequence: interruption of active implementation or compilation. The precise attribution and amount of lost execution time remain unresolved. No observed source deletion or lost pushed commit was found; that is not a claim that no in-memory work was interrupted.

## Impact

The eBPFOS goal was delayed and failure reports may have misattributed operator-caused interruption to worker instability. Real BusyBox echo/cat/shell had not passed before or after this event. No infrastructure outage, credential change, or workspace recreation was performed as mitigation.

## Configuration audit

No persistent configuration delta: no new runner, scheduler, resource limit, lifecycle setting, or cluster object. Existing full-permission sessions and the existing heartbeat were retained. This record does not authorize infrastructure mutations.

## Validation and rollback

The operator now reads the executable and exact resume-session UUID from the live process arguments before associating a process with a lane. Continuation checks search for that exact session, rather than treating a timeout or a guessed PID as proof of exit. Existing work is preserved and resumed through the same CLI session.

A delivered signal cannot be undone. Recovery is forward-only continuation from retained source and session state, not resetting Git, restarting the Workspace, rotating credentials, or killing other agents. A completed log alone is no longer used to justify terminating an unverified process.

## Remaining actions

- Done: disclose the identity-check failure and correct the existing supervisor handoffs.
- Done: replace inferred role/PID associations with live executable/session matching in current supervision.
- Open: verify subsequent implementation and full BusyBox acceptance; process availability is not completion.
- Open: historical attribution remains uncertain unless stronger original evidence becomes available; do not label the exits as proven OOM or spontaneous crashes.
