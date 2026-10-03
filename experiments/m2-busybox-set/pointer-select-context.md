# Constant pointer selects in diagnostic caller layouts

The matching 993-function BusyBox set has **221 compiled / 69 stock-verifier
admitted functions**. The same-IR pair is **221/68 → 221/69 (+0 compiled,
+1 admitted)**, adding `is_mergeable_anon_vma` with no lost admissions.
These are synthetic-entry load admissions, not compiled BusyBox execution
or native object bindings; `D_L` is unchanged.

| Arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Previous graph analysis | 221 | 68 |
| Constant pointer selects | 221 | 69 |
| Rule's change | 0 | +1 |

## Generic rule

The preceding set has 43 pointer-type and 38 invalid-access first failures.
Most larger preflight and external-BTF classes require separate import work.
This step addresses a generic caller-layout gap within the memory failures.
The graph already propagates actual constant integer caller arguments into
direct callees. It now uses that context to resolve pointer selects while
discovering roots and constant offsets for loads, stores, memory intrinsics
and direct-call arguments. An unknown condition selects neither arm, and
unsupported layouts keep their existing fallback.

The original pointer select, memory operations and source function bodies
remain intact. The analysis constructs only the diagnostic caller. Scalar
bytes remain unknown map inputs; typed pointers remain checked lookups and
stack spills. Existing map-key and stack allowances are unchanged, and the
stock verifier still checks the emitted program.

For the new admission, the previous graph omitted the selected field of a
pointer select. Its later load therefore saw a scalar. The new graph supplies
the missing typed child: the layout grows from 10 objects / 272 caller stack
bytes to 14 objects / 344 bytes. This is derived from IR and actual caller
arguments, with no function-name cases. It does not establish native
identity, lifetime, aliasing or synchronization. Arena compat isolation is
not verification.

## Matching set and validation

Raw evidence is `results/s-busybox-pointer-select-20261003/`, including
`paired-counts.json`, both `*-shared/coverage.tsv`, `newly-admitted.tsv`,
guest logs, load archives and the frozen replay recipe. The focused pair
was **9/4 → 9/5**. The full pair freshly loads every object in six real
four-vCPU KVM guests (`-enable-kvm -cpu host -smp 4`); all six record the
complete case count and `F_GUEST_END`.

The reused matching image is `.build/s-busybox-counter-fields/bzImage`,
SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The 993 executed names come from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`.
Linked IR remains outside results at
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
Clang/LLVM is Ubuntu 18.1.3; Linux 7.1.8 uses its stock verifier and unchanged
complexity limit. No kernel rebuild or verifier change was made.

One extraction supplies identical unit IR to both arms for all 269
preflight-cleared roots; the 724 unchanged preflight stops are reused.
F/P/U, imports, tables and map ABI are frozen from `3a0298ea`, with S's
counter-field machine plugin (`c434c50b`) and M3's wide-product ABI plugin
(`8f6cd71e`) in both arms. Both enable graph arguments, signed-offset layouts
and 4096-byte ×16 root maps; caller-context and IRQ-pair lowering remain off.
The control root plugin is the previous measured `root-complete.so`;
the candidate is `.build/s-busybox-pointer-fields/root-select.so`, built
from the saved `root-candidate.cpp`. Other lanes' concurrent root-array
experiments are excluded from this pair.

The previous complete set was **222/68**. This pair loses the BPF object
for `get_fs_type` in both arms (`backend_select`), preserving all previous
admissions. That shared extraction/codegen difference is not credited to
this rule. The rule itself changes compiled counts by **0** and admitted
counts by **+1**.

Host regressions cover true/false selections across direct calls, selections
between different roots, negative offsets, unknown and map-loaded conditions,
and oversized layouts. They compare every source function body's
instructions before/after. Existing committed graph, field and required-input
regressions also pass against the candidate plugin. Host checks are not KVM
execution evidence.

Completed assembly diagnostics are compressed, intermediate unit IR is
deleted, and finished unpacked guest inputs are removed after preserving
their archives. The minimal guest panics at its unsupported final `ioperm`
after `F_GUEST_END`; QEMU exits 0 and the shared wrapper returns 1 because
it expects debug-exit status 1. These are completed loader census results,
not successful shutdown or compiled-body execution claims.
