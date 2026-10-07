# Complete private file-counter closures — 2026-10-07

**New source functions: 2 compiled / 2 admitted / 2 running.**
`__file_ref_put` and its complete direct callee `__file_ref_put_badval`,
extracted from the canonical `2d3e88d9f` Linux LTO IR, run together in the
stock verifier's checked private-fixture caller context. No source callee
is omitted, replaced or registered as a native import.

| Measurement | Result |
| --- | --- |
| Distinct source functions | 2 |
| Linked definitions / direct calls | 3 / 3 (includes fixture entry) |
| JIT subprograms / bytes | 3 / 500 |
| Verifier instructions / unchanged budget | 182 / 1,000,000 |
| Paired KVM cases / differences | 1,024 / 0 |
| Guest CPUs / exit status | 4 / 0, both BPF and native guests |
| Host contract diagnostics | 24 pass |
| External source implementations | 0 |

The C++ write analysis now handles naturally aligned 32/64-bit scalar
atomic writes, preserving the actual IR operation, memory order and result.
It selects anonymous records from the exact prototype's BTF typedef,
including `file_ref_t.refcnt.counter`. Narrow/unaligned atomics and directly
pointer-derived atomic values remain unsupported. These source footprints
grant no write permission or reference ownership.

The existing section pass drops `.smp_locks` metadata; the existing MC lifter
maps the source locked compare-and-exchange to the ordinary BPF atomic.
Its `unmapped=1` diagnostic is the retained empty acquire compiler barrier;
the final closure audit rejects all nonempty unlifted assembly. The source
volatile recovery store, success/failure branches and compiled direct call
remain. Canonical `CONFIG_BUG=n` already removed WARN from the input IR.
The canonical callee's always-false return is optimized to `void`; the
fixture matches that actual LTO ABI and reports the source's false result.
The native arm normalizes only the component ABI and instrumentation
attributes and retains the original x86 assembly.

Sixteen boundary states cover positive, maximum, saturation, released/dead
and no-reference values. Equal and unequal observed counts exercise both
CAS outcomes. Returns, counter post-state and surrounding guard words match
the separately executed original native closure on identical logical inputs.
The native oracle and BPF test bed are separate four-vCPU KVM guests; the
test bed is clean post-removal kernel `29b9b93fd`, with NET/test_run enabled,
rather than the canonical minimal image. Compiler, source IR/BTF/config,
test image, object, final IR and verifier-source identities are in raw output.

This proves **private counter behavior and checked bounded accesses**. It
does not prove ownership-producing gets/puts, leaks/double-put rejection,
destruction, RCU reuse, preemption, concurrent reclamation, shared-object
authority or all-eBPF boot. No successful CAS manufactures a verifier-owned
reference. [Reference-count design](../../docs/idioms/reference-counts.md)
keeps those outstanding obligations explicit.

Raw: `results/u-reference-closures-20261007/final/`; host diagnostics in
`results/u-reference-closures-20261007/host-contracts.log`. The earlier
fixture include failure is retained in `driver-failure/`. Large IR and
images stay in `.build/`.

```sh
python3 experiments/u-imports/run-write-closures.py --pilot counters \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --build .build/u-reference-closures \
  --results results/u-reference-closures-20261007/final
python3 tools/componentizer/idioms/test_write_contract.py \
  --tool .build/u-reference-closures/write-contract
```

U's distinct scoped source closures move **4 -> 6 compiled, admitted and
running (+2 each)**. The four prior scalar/array/buffer pilots remain scoped
to their published caller contexts; no general idiom rollout is inferred.
M2 owns the canonical accounting join and must load this actual full object
on its pinned image before adding these two functions to its headline.
