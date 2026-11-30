# Queued-layout prototype — retained report

Archived on 2026-10-10. The [current report](../../experiments/proto/archive/runtime/queued-work-layout/analysis.md) remains one page. Original technical content below is preserved verbatim; commands retain repository working-directory context.

## Original README

# Queued callbacks carry a state layout as well as code

**Question.** Can queued work that captured an old-layout object be rebound
to new code, and does an RCU grace period account for that pending work?

**Setup.** Native GPL module in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0, QEMU 8.2.2 with KVM.
An ordered Linux work queue is held by a runtime blocker. Queue 2,000 jobs,
each with private old-layout state and a recorded implementation reference.
The old layout is `{id,count,flags}`; the new one is `{flags,id,count}`.
Both occupy 24 bytes. Publish new code and wait for `synchronize_rcu` while
all jobs remain pending, then release and drain the queue. Each callback
increments count; compare its observed id, count and flags with the expected
values for every job. Compare three policies:

- Rebind code alone, leaving all queued payloads in the old layout.
- Retain each job's old registration until it completes.
- While jobs are blocked, explicitly migrate their private payloads and
  transfer registration references to the new implementation before rebinding.

**Result.** All 6,000 callbacks completed. The code-only control had 2,000
layout mismatches and 2,000 wrong results: the first job's observed id was `100`
instead of `900000`, count was `21931` instead of `101`, and flags were
`900000` instead of `21930`. Both other policies preserved every value.
All three RCU grace periods ended with zero callbacks executed. The retained
registration policy still held 2,000 old references at that point and then
executed 2,000 old callbacks. The migrated policy held zero old references
and 2,000 new ones. Payload migration took 23.6 microseconds.

| Policy | Publication | RCU wait | Queue drain | Bad jobs |
|---|---:|---:|---:|---:|
| Code alone | 30 ns | 4.96 ms | 3.43 ms | 2,000 |
| Retain registrations | 50 ns | 15.92 ms | 7.00 ms | 0 |
| Migrate registrations | 30 ns | 4.90 ms | 0.275 ms | 0 |

After draining, every recorded job pointer was cleared and both reference
counts were zero. The queue was destroyed, the published entry cleared, and
the module unloaded without kernel warnings.

**What it teaches.** Queued work can outlive CPU quiescence without having
entered an RCU read section. Retaining its registration preserves behavior
but retains old code until the backlog drains. Rebinding requires compatible
state as well as compatible call signatures and object extent. Migrating
queued state works here because every payload and registration is known and
blocked together. These single-run timings are descriptive; the drain
differences do not establish a performance advantage between policies.

This is a native diagnostic with manually written migration, explicit
version tags and diagnostic reference accounting. It does not implement BTF
migration generation, discover arbitrary queued objects, test rearming or
rollback, unload individual versions during the test, prove a latency bound,
or establish eBPF admission. Both implementations remain allocated throughout.

**Raw.** `results/px1-queued-layout-20261010a/`: `console.log.gz`,
`build.log.gz`, `compiler-qemu.txt.gz`, `commands.json`, `summary.txt` and
`analysis.json`. The existing kernel image was read in place; temporary
module/initramfs files were removed.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py \
  --probe experiments/proto/archive/runtime/queued-work-layout \
  --out results/px1-queued-layout-new
```

Follow-up question: how does a callback that requeues itself participate in
the same state-layout change without creating another old-layout job?
