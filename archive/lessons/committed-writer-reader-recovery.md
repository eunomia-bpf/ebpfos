# Reader failure after writer commit could invite a duplicate append

When one provider has committed an append, returning an ordinary retryable failure or replaying that writer can duplicate completed work. A lagging reader must not serve stale data.

## What happened

The 2026-08-18 [historical plan-review](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/plan-review.md) rejected reader-first mutation and undefined writer-ahead failure handling. [historical independent-dispatch-plan](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/independent-dispatch-plan.md) places linearization at writer commit and closes reads while replay lags. [historical split-reader-repair-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-reader-repair-result.md) at `36ce510c` records an injected post-commit reader fault, exactly-once append, EREMOTEIO on a corrupt repair and successful later repair from writer state. Raw `/home/will/workspace/ebpfos/results/split-reader-repair-committed-20260818a`. It explicitly excludes reboot recovery, multi-route repair and lineage retirement.

The [complete reader-repair test patch](https://github.com/eunomia-bpf/ebpfos/commit/36ce510cd0f27df666b1177b1182c8088bd897f2) makes the partial-completion claim concrete. The injected append must return its full 96-byte count, increase writer counters once and change the writer map; the lagging reader must reject the following read with `EIO`. The corrupt-repair control then reads the reader map directly: its first byte must be the expected byte XOR 1, while the remaining imported bytes match the authoritative writer. Route counters, pending record and the admission gate must stay unchanged and closed. The later valid repair restores the full reader image and permits the tail read without another writer invocation. The [contemporary reader-repair report](https://github.com/eunomia-bpf/ebpfos/blob/8754a9f20/docs/tmp/provider-split-20260818/split-reader-repair-result.md) attributes this historical KVM result to parent `36ce510c`, kernel `99e60ab3`, Linux `7.1.8-g99e60ab33538`, at the already cited committed-run root; these are not new executions here.

The [kernel repair patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/99e60ab335382aa9f2b314222189cae6fcf57a3d) explains why validation failure does not mean an untouched reader: it imports the deliberately changed snapshot first, restores the expected snapshot byte, then validates the imported reader against that expected image. A failed validation leaves the route fenced rather than undoing the reader's hidden bytes. The successful path copies its reply before advancing the route frontier, clearing the pending delta and reopening. Inference: a reply-copy failure after import would likewise leave changed reader storage behind a closed route; that particular failure is not exercised by the cited August 18 test. This differs from undoing the acknowledged writer append or claiming that every failed repair preserves all private bytes.

## Root cause

A coupled operation has an irreversible visible commit before all replicas have caught up. Repeating the whole operation treats that partial completion as if nothing happened.

## Options and trade-offs

Importing into the closed reader reuses its storage and avoids a second reader instance, but a failed import/validation can leave that storage changed. The historical protocol therefore keeps it inaccessible and retries from the current authoritative writer image. Staging another candidate could preserve an untouched prior reader at extra storage and lifetime-management effort; neither option permits exposing stale reads or replaying the committed writer. Copying and validating the full image costs work while the route is closed; the report supplies no repair-latency bound. Today's [typed in-place data and migration](../../docs/design.md) need faithful failure visibility and completed-effect accounting, not restoration of this native/BPF replication mechanism. [kernel repair patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/99e60ab335382aa9f2b314222189cae6fcf57a3d), [contemporary reader-repair report](https://github.com/eunomia-bpf/ebpfos/blob/8754a9f20/docs/tmp/provider-split-20260818/split-reader-repair-result.md).

Reader-first execution risks exposing uncommitted bytes. Best-effort asynchronous replication risks stale Linux reads. Writer-first exact recovery preserves the committed operation but requires fencing, retained deltas and validation, increasing latency and effort. These source/state obligations must be implemented by compiled components; stock admission alone says nothing about replica coherence or speed.

## Decision and rule location

[Design P4/P5 and replacement](../../docs/design.md) owns Linux state, typed exports and atomic replacement; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps runtime policy in compiled components and stock verification unchanged. These hand-written native/BPF experiments are retired; their bounded results are not a compiled switching proof.

## Notice it early

Inject failure immediately after the real writer commit. Compare append counts, every returned prefix, writer state and a failed repair before reopening reads. Check hidden target bytes separately from unchanged route counters: the August corrupt-import control intentionally demonstrates that they differ. [complete reader-repair test patch](https://github.com/eunomia-bpf/ebpfos/commit/36ce510cd0f27df666b1177b1182c8088bd897f2).
