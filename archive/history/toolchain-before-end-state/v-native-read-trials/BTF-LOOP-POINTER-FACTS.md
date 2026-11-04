# Loop-carried native pointer facts, 2026-10-06

C++ LLVM/libbpf recovery `c2ef0bbb` now proves native pointer types through anchored
loop PHIs. Paired stock KVM loads remain **790 built / 22 accepted**.
Candidate classes (a)/(b)/(c) are **63/45/660**, versus control **65/45/658**.
Two first container errors clear, but **zero additional functions pass load
or run composed**.

## Observed compiler bug and generic fix

In `anon_vma_interval_tree_insert`, a native root-field load seeds an
`rb_node` pointer PHI. Its backedge loads either child field through a
selected address. The old fixed-point analysis waits for all PHI inputs to
have facts, while deriving the backedge requires the PHI's type. The two
selected field addresses also have different offsets despite holding the
same native pointer type. LLVM API inspection confirms this cycle in the
retained cut; no source or IR text matching is used.

Recovery takes an already known incoming native address as a private
hypothesis, then checks every incoming edge under it. Constant address
arithmetic and full-width casts retain the exact native BTF ID and offset.
Full-width non-atomic field loads derive their pointee types from matching
native storage. A selected load address may name different fields only
when all loaded pointee IDs and offsets agree exactly. The hypothesis is
published only after every edge reproduces the anchor. Existing known
facts take precedence; unresolved nested cycles, unknown inputs, narrowing,
variable offsets, mismatched offsets, types and tags remain excluded.

Nullable value edges retain the source's raw null guard. Null load-address
alternatives are not skipped. This establishes a storage type, without
granting trust or writable authority. Source comparisons, addresses, stores
and atomics are preserved. Enclosing record views still require the existing
native embedding and layout checks. The experimental read consumers remain
opt-in; kernel code, stock verifier semantics and budgets, and the upstream
classifier are unchanged. No deleted Python generator is restored or used.

## Paired measurement

Both arms freshly compile **59 targets: 35 container / 24 scalar**, using
identical retained cuts. All **65 source-unit hashes** match the preceding
[void-alias replay](BTF-VOID-POINTER-FACTS.md). The protected completed cut
has **1,006 roots**: **947 build outcomes / 731 objects** are reused,
with their recorded hashes checked. Both arms freshly load all 790 objects.
This is a targeted rebuild, not a fresh whole-cohort build or IR extraction.

The control uses `430623ad` type recovery before entry lowering and again
later. The candidate uses the new loop rule in those same positions, with
the unchanged protected compiler and read consumers. All 59 control objects
exactly match the recorded objects, ruling out a common recipe change as
the cause of the paired differences.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Built / accepted | 790 / 22 | 790 / 22 |
| First classes (a)/(b)/(c) | 65/45/658 | 63/45/660 |
| Container / scalar first failures | 35 / 24 | 33 / 24 |
| Container reads typed / target roots with reads | 13 / 7 | 17 / 9 |
| Container views | 21 | 25 |
| Native pointer reads typed | 186 | 186 |
| Target functions accepted | 0 / 59 | 0 / 59 |

The new rule reports **15 induction applications across nine target roots**
over the two type-pass placements. These are analysis counts, not distinct
admissions. Four additional container reads change two executables. A third object,
`set_task_max_allowed_capacity`, changes only outside executable sections:

| Function | Next raw failure |
| --- | --- |
| `anon_vma_interval_tree_insert` | `48: (7b) *(u64 *)(r7 +24) = r6` |
| `vma_interval_tree_insert` | `33: (7b) *(u64 *)(r6 +24) = r8` |

These store-ending logs remain class (c) under the unchanged checker.
There are no admission changes. The
[complete table](btf-loop-pointer-facts-6531-20261006.tsv) retains all build
outcomes, verdicts, classes, clusters and raw messages.

Real composition binds the unchanged 22 admitted objects and exercises **20
clean providers**, with **1,895 compiled calls / zero fallbacks**, successful
native-equal BusyBox output and no divergence. `kernfs_active` and
`tracefs_d_revalidate` remain unexercised. This is no composed coverage gain.

Both instruction-form audits cover **790 objects / 2,639 functions / 790
published exits / 50 KOperation sidecars**. No indirect calls,
reserved-register operands or invalid terminals are found. The native
fatal-bug no-return BTF flag is retained. The original 30 invalid-form fixes
at their LLVM IR origins remain in force.

The new host fixture proves ordinary linked traversal, nullable backedges
and selected addresses of equal native pointer fields. It verifies three
PHI-bearing functions and their exact enclosing casts, preserves raw guards,
and excludes unknown, differing-type/tag, narrowing, shifted, variable and
atomic backedges. Idempotence and **2,000 allocated native differential
chains** pass. Container, nine definition-parameter, eight pointer-consumer
and void-alias regressions pass. The initial fixture assertion incorrectly
assumed two PHIs; a nullable join adds another. Its diagnostic is retained,
and the corrected assertion counts proved functions while checking every
pointer PHI. Host checks are diagnostics; load and execution claims come
from KVM.

LLVM **18.1.3**, Linux **7.1.8**, protected matching runtime
`/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`; image SHA-256
`f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4`.
All three guests hold the shared KVM lock and use four vCPUs / 2 GiB.
All reach `F_GUEST_END`, exit zero and require no console recovery.
Four compile workers maximum; no kernel build or LTO link occurs.

## Raw evidence and disk

`results/v-loop-pointer-facts-6531-20261006.tar.gz` retains effective recipes,
118 freshly emitted objects, compiler artifacts/sources, LLVM/BTF origin
inspection, host checks, three guest transcripts, full form audits and the
complete census. Earlier V archives supply reused objects and exact source
cuts; this archive hashes the retained 65 inputs without duplicating IR.
Archive: **5,428 files / 35,039,494 bytes**; SHA-256:
`889ffac4a01b47cbd741a4ad5c48dd27f0d6839041bef8f509621f494c928cf4`. Every archived content hash is verified after packing,
and `gzip -t` passes. Completed owned variants and expanded results are
removed; the single active build root occupies 157 MiB.

**End counts: 22 accepted; classes 63/45/660; 20 clean composed;
new admissions 0.**
