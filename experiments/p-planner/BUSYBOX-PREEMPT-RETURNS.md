# BusyBox return keyed preemption context, 2026-10-03

The matching 993-function BusyBox set emits **221 BPF objects and admits 71
under the stock verifier** with the extended generic entry-context pass. A
paired full-set run changes **221/70 → 221/71 (+0 compiled / +1 admitted)**
against the prior pass. `_raw_spin_trylock` is the sole changed admission;
there are no lost compiled or admitted functions between these arms.

| Same-image arm | BPF compiled | Stock admitted |
| --- | ---: | ---: |
| Existing entry context | 221/993 | 70/993 |
| Return keyed entry context | 221/993 | 71/993 |

The source trylock disables preemption, enables it on failure, and leaves it
disabled on success. Its return value identifies the exit effect. The pass
now enumerates acyclic control-flow paths, requiring a constant integer
return and one proven preemption effect for each returned value. It refuses
loops, unknown indirect calls, ambiguous PHI edges, more than 32 exits,
and effects it cannot balance. For this source, the synthetic caller enables
preemption only after a successful return. The stock verifier sees that
branch and both stock preemption kfuncs. No verifier rule or limit changed.
The compiled source callee's `.text` bytes are identical across arms
(SHA-256 `60b605dc7080ff9eb5758ac60831034a47ade6c13966f59de1d879add5e0f2ce`).

The preceding complete diagnostic-root result was 222 compiled and 68
admitted. Enabling the existing context pass in both arms adds the two
unlock admissions and loses one nonadmitted `_raw_read_lock` object to
inline-assembly codegen. The new rule contributes only the additional
trylock admission. The combined 221/71 figure is therefore a different
pipeline from the preceding 222/68 figure; the paired 221/70 control is
the causal comparison.

Raw evidence: `results/p-context-20261003/full/`. Both arms used the same
image SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
the same saved LTO IR and table, Clang/LLVM 18.1.3, and Linux 7.1.8's stock
verifier. Each arm loaded all 221 objects in three real four-vCPU KVM guests
(100, 100, and 21 cases). All six logs have matching case begin/end counts,
`F_GUEST_END`, and QEMU exit 0. `paired.py`, plugin snapshots, per-unit logs,
objects, guest logs, and coverage tables remain in that directory. Large
assembly and duplicate guest archives were deleted; the kernel image and
133 MB linked IR remain in `.build/` and `/tmp/` respectively. The host
regression `test_entry_context.py` passes and checks that source bodies stay
unchanged.

These are synthetic-entry load admissions, not live BusyBox substitution.
Arena compat isolation is not verification; `D_L` is unchanged.
