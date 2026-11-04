# Guest Git rejection silently left kernel metadata empty

A command substitution can yield an empty value after its subprocess fails while the surrounding recipe still succeeds. Running Git under a different guest owner exposed this in a kernel identity record.

## What happened

The [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-26-unified-experiment-infrastructure-implementation.md) retains `results/experiments/application-file-sharing/20260726T-infra-application-file-sharing-v1/`: the grant/revoke oracle passed, but guest root running `git -C kernel rev-parse HEAD` was rejected because the shared checkout had a different owner. The recipe did not fail and saved an empty kernel_commit. Host-side capture and explicit guest consumption replaced the guest Git query; the v2 KVM rerun recorded the expected commit. The workload pass was preserved with its metadata limitation, rather than promoted to a complete experiment.

## Root cause

Git’s owner check rejected the guest call; the recipe failed to propagate that subprocess error. This cause is stated in the implementation report.

## Options and trade-offs

Capturing the required build fact on the host avoids guest Git and costs little orchestration. Checking actual subprocess status prevents silent emptiness. A global safe.directory exception suppresses the owner protection and was rejected; a new arbitrary product signature would not fix this recipe. Honest kernel identity supports Linux comparison, but this repair supplies no stock compilation or speed result. Current evidence must describe the real compiler and verifier without adding redundant admission gates.

## Decision and rule location

[AGENTS.md Rule hygiene and Execution evidence](../../AGENTS.md) owns one rule location and actual execution claims; [design Measurement](../../docs/design.md) owns native comparison and compiled execution. The historical namei runners were retired, so these repairs do not complete the present compiler.

## Notice it early

Run the actual guest recipe under its real UID and inspect the first stderr. Test failed substitutions before using their values in a success record.
