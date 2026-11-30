# Historical destination-only memory control

Superseded by the generic checked rule; this preserves the original evidence.

# Typed memory model: combined control and decision

**Current, 2026-10-10:** the [strict generic model](../idioms/memory-model.md) now rejects
the NULL-publication/reload/unchecked destination (8 instructions). An explicit
source NULL check admits; checked insertion and canonical pointer-chain reads
each match 64/64 cases in separate native/candidate KVM guests. The required
wrong-value, authority and expired-reference negatives reject. Work continues
without an operator wait on checked image-wide facts and construction/publication.
Canonical LRU currently rejects on its nullable destination; hlist/rbtree and
typed CPU-storage gaps remain. No source checks are inserted into canonical IR,
and no product rule or WK gain is claimed.
[All current verdicts and CSV](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md).

The matrix below is the earlier destination-only candidate, historical only.

## Candidate and complete verdicts

Component arguments are `PTR_TO_BTF_ID`, trusted only where entry/caller
invariants justify it. Ordinary BTF walks retain pointee types, not general
trust or lifetime. The compiler supplies each function's exact source write
set, including inlined bodies. The isolated L1 program type checks field
identity and width through stock `btf_struct_access`; stock analysis and limits
are unchanged. This hook receives **neither the stored-value register nor
current subprogram**. Refusing multi-function writes does not solve value or
destination-lifetime safety. The unsafe patch is removed from the kernel and
retained only as a diagnostic under `tests/typed-kernel-memory/`.

All cases below loaded in real **four-vCPU KVM**. Successful messages are the
verifier's `processed N insns (limit 1000000)`, abbreviated below.

| Required case / source | Verdict and decisive verifier message |
| --- | --- |
| Two-level `device_is_bound`: `dev->p->knode_driver.n_klist`; trusted and untrusted globals | Both admitted: `processed 16 insns`; `Validating device_is_bound() func#1...` |
| Write through loaded `next`, allowed `list_head.prev` | Raw calibration admitted: `processed 5 insns`. Actual canonical `__bpf_lru_node_move_to_free` still rejects: `R1 is ptr_bpf_lru_list invalid variable offset: off=48, var_off=(0x0; 0x4)` |
| Same write, omitted or wrong field | Both reject: `field missing from write table type=37345 off=8 size=8`. Actual LRU without table rejects: `type=28731 off=56 size=8` |
| Negative: scalar `7` into allowed pointer slot | **Admitted unsafely:** `processed 6 insns`; never executed |
| Original per-CPU struct read: `rcu_is_cpu_rrupt_from_idle`, `context_tracking` | Admitted: `processed 20 insns`, full-width source reads |
| Original per-CPU struct write: `sched_idle_set_state(NULL)`, `rq.idle_state` | Admitted: `processed 6 insns`; exact source field table; load-only, specialized valid NULL input |
| Global receives loaded `task->group_leader`, calls global `task_prio` | Trusted/untrusted admit: `R1=rcu_ptr_task_struct()`; `Validating task_prio() func#1...`; `processed 9 insns`. RCU whitelist does not establish arbitrary loaded-pointer trust |
| `current_task` slot loaded as memory, then dereferenced | Rejects: `R1 invalid mem access 'scalar'` |
| Typed current-task producer, actual `task_prio` | Diagnostic type/helper global admits: `processed 9 insns`. Existing single-GS KOperation with inlined source admits: `R0=trusted_ptr_task_struct()`; `processed 4 insns`. Canonical global-call variant rejects: `arg#0 reference type('STRUCT task_struct') is ambiguous` |
| Scalar per-CPU `cpu_number` / `this_cpu_off` | Reads admit: `processed 4 insns`; writes reject: `R0 cannot write into rdonly_mem` |

## Execution, limits and consequence

Separate native/candidate guests match **64/64** `device_is_bound` outputs on
four valid private topologies. Current-task KOperation plus unchanged inlined
`task_prio` matches **5/5** results (nice 0,1,5,10,19): eBPF reads the live task;
the separate native oracle runs original IR on a source-layout private task
whose priority comes from `getpriority`. JIT export shows one GS-relative MOV,
then the original field read. Moving the unchanged syscall test-run routine
into BPF core enables this CONFIG_NET=n execution; no verifier change.
U's writes and invalid-pointer cases were not executed. Published
[PX3 fault controls](../../experiments/proto/archive/native-abi/untrusted-btf-faults/analysis.md) on
a different image confirm typed reads return zero where native exception
recovery retains its sentinel and fault flag. [Dependent-store controls](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md)
show that guessed fault status changes store effects; P4 remains open. These
prototype observations do not establish general lifetime or pointer-store safety.

**Open:** sound pointer-value/lifetime writes, per-function authority attribution,
canonical global BTF ambiguity, and whole-per-CPU DATASEC typing. No replacement
storage representation or narrow contract is adopted. WK `212020Z` has **4,036
potentially relevant first failures**, not predicted admissions; **zero landed
WK gain**. [Per-CPU rule](../idioms/per-cpu-pointers.md), [reproduction/identities](../../tests/typed-kernel-memory/README.md).
Raw archives: `results/u-typed-memory-20261010.tar.gz` and
`results/u-current-task-control-20261010.tar.gz`; their retained summaries
separate load, execution and differential scope.
