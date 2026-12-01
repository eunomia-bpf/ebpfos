Archived before the generic typed-store control. The current decision and verdicts are in [memory-model.md](../idioms/memory-model.md).

# Memory model — maintainer decision, 2026-10-10

**Decision (maintainer, 2026-10-10): option (b)**, a generic, upstreamable
verifier rule that checks the stored value and its lifetime as well as the
destination field and the writer's authority. Next: the decisive control
at the end of this page. If it admits any wrong-value, incompatible-pointee,
unauthorized or expired-reference store, (b) fails and the question returns
to the maintainer.

This approval changes P3's former unchanged-verifier requirement only for the
generic typed-store check. Budgets stay unchanged. Options (c) and (d) still
conflict with the current layout/storage or safety requirements; none is a
proven whole-kernel solution.

## Requirement and measured boundary

Compiled Linux must follow pointers loaded from objects and write through them,
preserving addresses, layouts, aliasing, atomics, RCU and ownership across calls
and switches. Field bounds prove neither liveness nor stored-value safety.

| Current stock machinery / control | What it establishes |
| --- | --- |
| Bounded `PTR_TO_MEM` arguments | Byte bounds; ordinary loads produce scalars, including bytes representing pointers. Loading the original `current_task` slot then dereferencing rejects: `invalid mem access 'scalar'`. |
| Walked `PTR_TO_BTF_ID` | BTF field bounds and pointer types for supported walks; ordinary kernel-object writes default to `only read is supported`. Walking does not generally preserve trust or lifetime; RCU/whitelisted fields have specific rules. |
| Removed destination-only L1 candidate | Checks destination type, offset and width, **not stored-value register or current subprogram**. Allowed `list_head.prev = 7` admits (6 processed instructions); missing/wrong field rejects. Never executed. |
| Real `__bpf_lru_node_move_to_free` | U rejects its variable offset (`off=48, var_off=(0x0; 0x4)`); PX2 rejects unavailable writer ownership. Neither establishes a safe pointer-store model. |
| Original per-CPU objects | Struct reads admit; scalar slots are read-only; whole-DATASEC producer BTF rejects. A GS delta is not a bounded base. Instance arrays are retired. |

Evidence: [U combined control](kernel-writes.md), [per-CPU control](per-cpu-pointers.md),
[PX2](../../experiments/proto/archive/typed-memory/typed-memory-gap/analysis.md), and
[key data](memory-model-evidence.csv). These are four-vCPU KVM observations,
not landed admissions. PX2's ELF BTF `EINVAL` fallback used static subprograms;
its trusted/untrusted labels did **not** test global contracts. U's corrected
controls did independently validate globals, as described below. Valid-object
`device_is_bound` outputs matched 64/64 separate native/BPF runs. Invalid-pointer
execution was not tested by U. Published [PX3 fault controls](../../experiments/proto/archive/native-abi/untrusted-btf-faults/analysis.md)
on Linux #63 (a different image) do measure it: typed reads return zero on
unmapped/crossing loads, while native exception recovery retains its sentinel
and fault flag. In [fault-dependent stores](../../experiments/proto/archive/native-abi/fault-conditional-store/analysis.md),
3,840 compiled calls show value-based fault guesses miss 384 stores and issue
768 extra stores; explicit helper status preserves that bounded store protocol,
not the native fault result. Native observations precede compiled observations
in one prototype guest, not U's separate-guest oracle. These constructed
controls prove neither object lifetime nor global argument contracts.
Equivalence needs a proved valid-access domain or faithful source fault handling.

## Options

| Option | Verifier/L1 and safety obligation | Linux fidelity / performance / WK reach |
| --- | --- | --- |
| **(a) Stock unchanged; generic per-pattern contracts** | Compiler proves bounds, nullability, origin, lifetime and stored-value/escape safety using existing references/RCU/typed exports. L1 supplies genuine machine/context facts. Destination-only permission or scalar-to-trusted-pointer assertions are unsound; unknown cases reject. | Original layouts where proved; additional calls/branching/ABIs cost code and verification time, unmeasured. Reaches unknown subsets of the screen below; general pointer storage remains unestablished. |
| **(b) Typed pointer stores; verifier extension** | Generic upstreamable rule sees destination **and value**, active function, BTF field and authority. Checks width/pointee compatibility (including interior pointers), nullability, address space and lifetime/ownership transfer. Reads retain only justified trust. Reject 7, expired references and unrelated authority. Type equality cannot prevent use-after-free: non-owning links need verified object/lock/RCU invariants; ownership transfer is explicit. L1 supplies typed entry/CPU facts and checked authority; compiler emits contracts, not safety assertions. | Preserves addresses/layouts and ordinary load/stores. Potentially no extra plain-access instructions; verification/resource-operation cost unmeasured. Targets the full screen conceptually; extent, variable-offset and lifetime barriers remain. Needs an operator-approved P3 change. |
| **(c) Confined region, arena style** | Stock arena confines addresses, not stored-pointer type/lifetime or field ownership. Scalar 7 can corrupt within-region state. Object/authority safety needs additional verification. L1 supplies region mapping and retirement. | Stock 32-bit arena addressing/JIT base translation cannot preserve arbitrary Linux addresses/per-CPU areas; existing 64-bit regions need new verifier/JIT support. Conversion, mapping and fault costs unmeasured. Same screen is relevant; **no measured compatible subset**. Requires relaxing storage and/or safety, as an end-state alternative, never a coexistence tier. |
| **(d) BPF allocated objects and kptr fields** | Stock kptr slots check values/reference transfer and reject scalar corruption; referenced slots require exchange. This does not type-check every ordinary pointer field. Compiler translates allocations, links, frees and ownership; locks/field authority remain obligations. | Changes allocation/layout conventions and pointer-field operations; arbitrary Linux identities, unions, interior links and per-CPU storage are not automatically preserved. Allocation/exchange/refcount costs unmeasured. Representable allocated-object/link subsets only; fraction unknown. Needs a layout/design change. |

Mechanisms: stock [`check_ptr_to_btf_access` / `check_map_kptr_access`](../../kernel/kernel/bpf/verifier.c),
and [`arena.c`](../../kernel/kernel/bpf/arena.c).

**Reach is a screening estimate, not predicted gain.** Completed WK `001808Z`
has 20,965 functions, 2,813 admitted. Its disjoint first-failure categories
include 3,711 CPU/context bindings, 146 store stops, 119 scalar dereferences,
171 nullable-memory accesses and 69 nullable-pointer arithmetic failures:
**4,216 candidates (20.1% of functions; 23.2% of non-admitted functions)**.
All four options intersect this pool, differently; none has measured admission
coverage. CPU instruction lifting, bounds, ownership and later failures remain.
The older U screen was 4,036 on `212020Z`, a different round. Core hubs
`copy_from_kernel_nofault` and `_prb_read_valid` each block about 8,900 closures;
those overlapping closure counts must not be added. [WK](../../experiments/wk-whole-kernel/STATUS.md).

## Recommendation and one decisive control

Prefer **(b)** for investigation because it preserves Linux data and makes
the missing check explicit. Approve only a value-aware, lifetime-aware rule,
not merely a wider field hook. If unchanged stock semantics remains absolute,
only (a) is compatible; its whole-kernel feasibility remains open.
Readers/writers must share the live BTF layout and ownership epoch; migration
quiesces users and republishes compatible code and object graphs together.

**BTF prerequisite is already repaired in U's diagnostic:**
[preparer](../../tests/typed-kernel-memory/prepare.cpp) emits named `ctx`
parameter debug metadata; [loader](../../tests/typed-kernel-memory/control.cpp)
requires a usable program BTF fd. Archived logs say
`Validating device_is_bound() func#1...` (16 instructions) and
`Validating task_prio() func#1...` (9), with distinct trusted/untrusted argument
states. This establishes those global read contracts, not arbitrary pointer
trust. Raw: `results/u-typed-memory-20261010.tar.gz`; CSV above. Do not reuse
PX2's optional-BTF fallback as the baseline.

**Approved decisive control; not executed yet:** one
four-vCPU KVM matrix on the canonical configuration with the proposed generic
rule, unchanged limits. Keep source readers/writers as independently checked
`BTF_FUNC_GLOBAL` functions, named parameters and matching image BTF; require
actual global validation, not inlining/static fallback. Include the actual LRU
writer (any separate offset failure stays visible), a loaded-pointer list
insertion, and global-to-global typed-chain calls. The valid live/authorized
insertion must admit; the same store must reject with scalar 7, incompatible
pointee, missing field, authority belonging only to another global, or expired
ownership/RCU lifetime. Correct BTF with an invalid global-call argument must
also reject. Execute only admitted valid cases, comparing complete list topology
and effects against original Linux in a separate guest. Any wrong-value or
expired-reference admission defeats (b); a rejected real body remains an open
problem. WK alone subsequently measures image-wide gains.
