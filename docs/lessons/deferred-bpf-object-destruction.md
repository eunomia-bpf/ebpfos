# Closing descriptors did not reclaim BPF objects immediately

Last-reference release and physical object reclamation can occur at different times. An immediate ID lookup after close can misreport retained ownership when destruction is correctly deferred.

## What happened

The 2026-08-18 [lineage-retirement result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md), commit `51a6506f`, records a failed preflight that exposed program-used-map teardown through RCU/workqueue. The oracle changed to bounded eventual ENOENT after all held E4 FDs were closed. Raw successful rerun: `/home/will/workspace/ebpfos/results/split-lineage-retire-committed-20260818a`. It explicitly does not establish revocation while another process retains a descriptor or liveness for a nonreturning call.

## Root cause

The test equated synchronous close with completed deferred destruction, while programs still release map references asynchronously.

## Options and trade-offs

Immediate absence is simple but rejects legal stock lifetime behavior. Bounded eventual absence plus exact holder accounting costs waiting and diagnoses this observed issue. Waiting alone can hide a leak, so old acquisition/use counters and known references remain necessary observations. This preserves stock semantics and Linux ownership; it establishes no bound on general retirement latency or runtime speed.

## Decision and rule location

[Design component replacement and ownership](../design.md), [AGENTS.md bounded evidence](../../AGENTS.md). The historical oracle defect was repaired; complete compiled retirement remains open.

## Notice it early

List program, map, userspace and deferred holders separately. Observe acquisition closed, references released and eventual disappearance without claiming synchronous destruction.
