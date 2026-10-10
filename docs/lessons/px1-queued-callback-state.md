# Queued callbacks retain code and captured state layout

Publishing a new callback does not convert the state already captured by pending jobs. A queue can hold those jobs beyond a CPU grace period, before any callback has entered an RCU read section, so code retirement and layout migration must account for the pending holders together.

## What happened

On 2026-10-10 [69b45e3e](https://github.com/eunomia-bpf/ebpfos/commit/69b45e3e) queued 2,000 native jobs behind a blocker in four-vCPU KVM. Both state layouts occupied 24 bytes. Rebinding code alone produced 2,000 wrong results; retaining old registrations or explicitly migrating blocked payloads and registrations preserved every tested value. All RCU grace periods completed with zero callbacks executed; the retained policy still had 2,000 future old-code calls. See [the report](../../experiments/proto/queued-work-layout/README.md) and `results/px1-queued-layout-20261010a/console.log.gz`.

After drain, diagnostic references were released. Both implementations stayed allocated, migration and registry were manual, and neither individual unload, rollback, rearming nor BPF admission was tested. This lane did not repeat the run.

## Root cause

Queued work had not entered a read-side section, so CPU quiescence did not exhaust future old-code holders. A matching callback signature and object size did not imply layout compatibility.

## Options and trade-offs

Retaining each old registration preserves captured-state semantics but delays retirement until backlog completion. Migrating all blocked payloads and registrations can release old holders earlier, but requires a complete registry, quiescence and coordinated conversion. Rebinding code alone is cheap and incorrect for the tested layouts. Native single-run drain timings do not establish a policy performance ranking. P5 needs these obligations implemented in admitted compiled code, including rearming and rollback.

## Decision and rule location

[Design Safety](../design.md) owns effect-ledger holders, whole-call epochs and coordinated type migration. The prototype supplies bounded native evidence; it adds no native coexistence route.

## Notice it early

Hold a queue before callback entry, complete a grace period, and count outstanding code/state holders before releasing it. Test equal-sized reordered layouts.

## Related lessons

[px1 callback entry snapshot](px1-callback-entry-snapshot.md), [effect ledger retirement](effect-ledger-retirement.md), [stale pointee layouts](stale-pointee-layouts.md), [px1 migration interior pointers](px1-migration-interior-pointers.md).
