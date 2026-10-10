# Memory model — publication lifetime unresolved, 2026-10-10

The operator approved option **(b)** on 2026-10-10: one generic, upstreamable
stored-value/type/lifetime check, with L1 supplying per-function field authority
and unchanged verifier budgets. **The initial diagnostic failed:** it admitted NULL
into `task_struct.group_leader`, which stock reads classify as a never-NULL RCU
pointer. The wrong-value program was **never executed**. Implementation stopped
as instructed. The renewed control shares stock read-side field facts and now
rejects that NULL store, plus three related probes. **The control is still
incomplete:** valid persistent list/LRU publication remains unmodeled. The
kernel checkout is restored; diagnostic patches remain only under tests. No
compiler rollout, kernel-submodule commit, or WK admission gain is claimed.

## Requirement and rule boundary

Linux loads pointers from objects and writes through them without changing
addresses, layouts, aliasing, lifetime or ownership. Stock bounded `PTR_TO_MEM`
loads return scalars; BTF walks preserve supported pointee types but not general
trust, and default kernel-object writes are read-only. Destination-field
permission alone admitted scalar 7 in the previous failed L1 candidate.

The new diagnostic checks stores before subsystem hooks: exact pointer-field
bounds/width, stored BTF pointee/interior offset, address space, nullability,
modeled lifetime, and the active subprogram's authority. Authority rows use
`func_info_idx`; their BTF identity is checked against the loading image. It
rejects unmodeled cross-object publication rather than assuming a live reference
outlives its destination. Store nullability now reuses stock `type_is_trusted`
and `type_is_rcu` field/type predicates, even outside the writer's RCU section:
a later reader can enter it. No read analysis or budget is weakened.

## Complete four-vCPU KVM verdicts

Canonical configuration plus diagnostic L1; LLVM 18.1.3, kernel base
`286c34d8b`, image **#1**, SHA `56ad7ed824409748…`; limits unchanged.
**39 verdicts: 9 admitted, 30 rejected; one prerequisite untested.**
Source globals have named parameters, usable program BTF, `BTF_FUNC_GLOBAL`,
and actual independent validation. An initial static-LRU attempt is retained
and excluded. Messages below omit the common `pointer store:` prefix.

| Case | Verdict / decisive verifier message |
| --- | --- |
| Real canonical `__bpf_lru_node_move_to_free`, trusted global | Reject, 13 processed: `destination lifetime or ownership transfer is unmodelled` |
| Same real writer, untrusted global / no authority | Reject, 13: `destination is not writable` / `field authority missing for func#1 type=28799 off=56 size=8` |
| Loaded-pointer list insertion | Reject, 5: `destination lifetime is unmodelled` |
| Nullable list-field NULL calibration | Admit, 8 processed; not executed |
| Scalar 7 in pointer field | Reject: `stored value is not a BTF pointer` |
| Immediate 7 / atomic add of 7 | Both reject: `immediate is not a nullable null pointer` |
| Incompatible pointee | Reject: `incompatible BTF pointee` |
| Per-CPU value in ordinary pointer field | Reject: `incompatible address space` |
| Partial pointer store | Reject: `cannot access ptr member prev with moff 8 in struct list_head with off 8 size 4` |
| Missing field / authority belonging only to another global | Both reject: `field authority missing for func#1 type=37455 off=8 size=8` |
| Live RCU publication / store after RCU unlock | Both reject: `destination lifetime or ownership transfer is unmodelled` |
| Live reference publication followed by release | Reject: `destination lifetime or ownership transfer is unmodelled` |
| Store after actual `bpf_task_release` | Reject: `stored value is not a BTF pointer`; acquired reference was invalidated |
| Invalid global argument, correct named BTF | Reject, 2: `Caller passes invalid args into func#1 ('task_prio')`; `R1 type=scalar expected=ptr_, trusted_ptr_, rcu_ptr_` |
| Invalid context argument to global writer | Reject, 2: `arg#0 expects pointer to ctx` |
| Two-level `device_is_bound` reads, trusted/untrusted globals | Both admit, 16 processed; `Validating device_is_bound() func#1...` |
| Loaded `group_leader` passed to global `task_prio`, trusted/untrusted | Both admit, 9 processed; `Validating task_prio() func#1...` |
| Current-task typed helper into global `task_prio` | Admit, 9 processed; helper control, not GS lowering |
| NULL into never-NULL `group_leader`, `real_parent`, `cpus_ptr` | All reject, 5 processed: `NULL violates read-side nonnull field`; independent `writer#1` |
| Immediate NULL into `group_leader` | Reject, 5: `immediate is not a nullable null pointer` |
| NULL into `cgroups` | **Not tested:** configured field absent (`CONFIG_CGROUPS=n`), no verifier call |
| Per-CPU `rcu_data.cpu` field read / write | Read admits, 4; write rejects, 3: `destination lifetime is unmodelled` |
| Current-task slot load and dereference | Reject, 4: `R1 invalid mem access 'scalar'` |
| Scalar `cpu_number` / `this_cpu_off` read / write | Reads admit, 4; writes reject, 3: `R0 cannot write into rdonly_mem` |

[40-row CSV](../../experiments/u-imports/typed-store-read-facts-20261010.csv),
[analysis/identities](../../experiments/u-imports/typed-store-read-facts-20261010.md),
[initial wrong-NULL counterexample](../../experiments/u-imports/typed-pointer-stores-nullability-20261010.csv).

## Remaining requirement before landing

Separate native/candidate guests match **64/64** original `device_is_bound`
outputs on four valid private topologies. No pointer writer was executed;
complete list-topology/effect equivalence is **unestablished**. Typed read JIT
fault handling can return zero where native Linux faults; this control tests
valid objects and does not resolve that semantic difference.

A viable (b) must preserve all effective read facts; the nullability retry is
only one bounded check of that obligation. It still needs a generic
persistent-lifetime/ownership-transfer relation: “live at this instruction” is
insufficient for a pointer left in another object's field. The valid insertion
and real LRU writer still reject. Do not replace those obligations with field
permission or trusted-argument assertions. Epoch changes must quiesce users
and republish compatible code and live object graphs together.

WK `001808Z` screened **4,216/20,965 (20.1%)** functions across CPU bindings,
stores, scalar dereferences and nullable accesses; this is a candidate pool,
**not predicted admissions**. WK alone measures any eventual landed rule.
The [previous options/evidence](../history/2026-10-10-memory-model-before-store-control.md)
retain why arena confinement or BPF allocated/kptr layouts do not preserve the
current Linux storage design. No alternative representation is adopted.
