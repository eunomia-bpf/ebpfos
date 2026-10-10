# Publishing configuration did not validate the consumer configuration

Atomic file publication and application configuration validation are different operations. Treating a filesystem publisher as the application validator gives the wrong rejection and rollback model.

## What happened

The July 28 [service-rotation plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-plan-review.md) rejected attributing invalid nginx syntax rejection and old-generation retention to Kubernetes AtomicWriter. AtomicWriter validates projected paths and removes old timestamp directories; nginx owns syntax validation and whether an old worker remains active. The repaired plan put nginx validation and service behavior in their actual owners. This was a plan defect, not an executed AtomicWriter rejection of bad nginx syntax.

## Root cause

The plan combined namespace publication with the consumer’s parser and process lifecycle, although their contracts and failure points differ.

## Options and trade-offs

Keeping publication and consumer validation distinct preserves Linux filesystem behavior and application responsibility at modest controller effort. A publisher that parses nginx adds policy and couples the filesystem to one application. Retaining old files artificially may simplify rollback but changes the source publisher’s lifecycle. Today’s component owners and typed exports express these real responsibilities; stock memory-safety admission cannot establish valid nginx configuration. No performance result followed from the plan repair.

## Decision and rule location

The historical plan was corrected; the service experiment subsequently failed its preflight for other reasons. [Design Components and Measurement](../design.md) owns field/operation ownership and source oracles; [AGENTS.md Product architecture](../../AGENTS.md) keeps policy in compiled code.

## Notice it early

For each rejection and retained object, name the source function and owner that produces it. Test publication success followed by consumer rejection rather than assuming they share one verdict.
