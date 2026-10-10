# An HTTP response did not prove configuration reload

A service can return expected bytes without loading a new configuration, particularly when the test changes response files directly or an old worker keeps serving them. A response-only oracle can miss a failed reload.

## What happened

The July 28 [service plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-plan-review.md) required response-content roots outside the selected configuration paths and actual reload evidence. The repaired protocol retained one master, sent SIGHUP, observed worker replacement and the selected configuration’s logical contents, and checked new HTTP requests. The [V2 result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-result-review.md) retained the failed readiness run rather than claiming those unexecuted transitions. This was an oracle defect discovered during planning, not an observed accepted false reload.

## Root cause

The proposed observation could change independently of the operation being claimed, and retained old service state could satisfy it.

## Options and trade-offs

Observe consumer reload and independently selected configuration alongside HTTP bytes, at additional process/controller work. HTTP-only tests are cheap service diagnostics but have narrower scope. Editing response files directly changes the experiment’s causal path. Requiring the actual worker transition preserves nginx’s source lifecycle; the exact observation method must fit the guest configuration. Stock admission and valid pathname selection do not prove reload, and this plan repair establishes no downtime or speed bound. Today’s compiled runtime must preserve real service continuation.

## Decision and rule location

The plan was repaired; full service-rotation execution remained unproved. [Design Execution and Measurement](../design.md), [switching proof scope](switching-proof-scope.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own observed continuation and honest scope.

## Notice it early

Construct a control where the old worker survives and still serves plausible bytes. Confirm the oracle detects the absent reload rather than passing solely on content.
