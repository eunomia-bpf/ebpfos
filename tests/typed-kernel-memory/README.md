# Typed kernel memory control

An isolated feasibility control for U's operator-approved memory-model task;
not a component runtime or a compiler rollout. `prepare.cpp` uses LLVM APIs to
wrap selected bodies from the canonical IR. It preserves pointer reads and
uses existing source BTF access metadata for a diagnostic field table. The
per-CPU cases select the original kernel symbols with `this_cpu_ptr`; no
instance arrays, copied objects or scalar-to-capability conversion are used.

`l1-candidate.patch` applies to kernel base
`fa4111f7e3e96f3cdccd8ddb3ad2ccadb7106695`. It introduces a diagnostic component
program type using upstream tracing helper contracts, kernel-supplied typed
context pointers and the stock `btf_struct_access` hook. No verifier analysis
or limit is changed. Write programs are loaded only: their test-run operation
is disabled. The negative scalar-to-pointer-field control must be rejected
before this hook can be a safe product implementation. The hook also lacks
current-subprogram context; it refuses writes in multi-function programs.

Build one image using the canonical `kernel.config` and pahole 1.31, then:

```sh
python3 tests/typed-kernel-memory/run.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --btf .build/u-endstate-kernel/vmlinux \
  --types-plugin .build/wk-whole-kernel/20261010T001808Z/types.so \
  --build .build/u-typed-memory \
  --out results/u-typed-memory-20261010
```

The runner extracts only five real functions, never a whole-image batch. It
runs four-vCPU KVM guests separately: the canonical native image and the
candidate L1 image. Only `device_is_bound` executes, on private valid object
graphs (64 inputs, four distinct topologies). List and per-CPU writes never
execute. Synthetic raw-instruction calibrations are labeled separately from
source-body admission. Complete verifier logs, JIT bytes, commands and image
identities go to raw results. Canonical inputs remain at their original paths.

## Result, 2026-10-10

Canonical native image `2d3e88d9f`; candidate base `fa4111f7` plus this patch,
identical configuration, LLVM 18.1.3 / pahole 1.31. The saved verifier-source
diff contains only existing L1 KOperation payload plumbing; upstream memory
analysis, BTF checks and limits are unchanged. Both guests report four CPUs.

| Case | Stock verdict / decisive log |
| --- | --- |
| `device_is_bound`, trusted / untrusted | Admitted (16 processed instructions each), global independently checked |
| `task_prio` via typed current-task helper | Admitted (9) |
| `task->group_leader` into trusted / untrusted global `task_prio` | Admitted (9 each); trusted variant's loaded pointer is `rcu_ptr_task_struct` |
| Original LRU writer, eight recovered source fields | Rejected: `R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4)` |
| Same LRU writer without field table | Rejected: `field missing from write table type=28731 off=56 size=8` |
| Original `sched_idle_set_state(NULL)`, one source field | Admitted (7); field identity is `rq.idle_state`, offset 2864, width 8 |
| Original `rcu_is_cpu_rrupt_from_idle` | Admitted (20); full-width source reads preserved |
| Raw list write with allowed field | Admitted (5) |
| Raw list write with omitted / wrong field | Rejected (3 each): `field missing from write table type=37345 off=8 size=8` |
| Raw scalar `7` into allowed pointer slot | **Admitted (6), unsafe; never executed** |
| `current_task` slot load then dereference | Rejected: `R1 invalid mem access 'scalar'` |
| Scalar `cpu_number` / `this_cpu_off` | Reads admitted (4); writes rejected (3): `R0 cannot write into rdonly_mem` |

Only `device_is_bound` ran: **64/64 outputs equal** in separate native and
candidate KVM guests, with four distinct valid private object topologies.
Four of five distinct real source bodies were admitted in this diagnostic;
this is **zero landed WK gain**, not a full-run or closure result.

**The candidate is not safe to adopt.** Its field hook checks the destination
but cannot check the stored value; the walked plain BTF destination also lacks
a proved lifetime. The hook lacks current-subprogram context and therefore
refuses all multi-function writes. The kernel patch has been reversed from the
shared product tree and is retained only to reproduce these load controls.
All writes were load-only, and the candidate test-run hook rejects field-table
programs. Invalid pointers were not executed: upstream probe-memory JIT
exception handling returns zero where native source can fault.

Exported JIT bytes call `this_cpu_ptr`; the helper's native body uses a GS
load plus add. **No single-GS per-CPU KOperation emission is proved here.**
Likewise, current-task typing used the standard helper contract; its dedicated
single-GS emitter was not exercised by this control. These stay open rather
than silently counting a helper call as an end-state machine operation.

Raw archive: `results/u-typed-memory-20261010.tar.gz`; retained
`results/u-typed-memory-20261010/summary.json`. The archive contains complete
serial/verifier output, source/image identities, commands, the selected BPF
objects and JIT bytes, field tables and failed setup attempts. No canonical
IR, BTF or image is copied. `wk-reach.json` records 4,036 disjoint first-failure
rows potentially relevant to this model, not a predicted admission gain.
