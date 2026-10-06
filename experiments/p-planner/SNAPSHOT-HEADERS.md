# Compiler snapshot repair (2026-10-06)

Fresh compiler preparation after `c6a431dc` failed before cohort compilation:
the snapshot omitted `asm_string_store.h`. The legacy inventory snapshot also
missed that include, and its lifter snapshot omitted `koperation_result.h`.
Cold builds now copy the committed dependencies instead of relying on headers
left by an earlier run.

The complete unified preparation exposed a second real failure:
`subprograms.h` includes `../debug_linkage.h`, which cannot resolve when the
header is flattened into the build root. Preparation now copies the committed
componentizer headers with their directory layout. C++ sources compile in a
separate directory with the matching header search paths; obsolete flattened
headers in a reused build cannot override them. Native metadata overrides
receive headers from their own frozen revision. Python only copies committed
files and invokes the compiler; it interprets no source or IR.

## Checks

- Cold lifter failure reproduced (`asm_string_store.h` missing).
- Lifter and MC inventory build in an empty snapshot directory after repair.
- Freshly compiled lifter passes **90,009 native differential cases**, nine
  unsupported-form exclusions, two open-SP exclusions and seven BPF codegen
  fixtures. MC inventory reports STOSQ/STOSB for the regression constraints.
- An older revision removes the optional string-store header from a reused
  inventory snapshot; the current revision restores its exact committed bytes.
- Full unified preparation succeeds: 18 LLVM plugins and two native metadata
  tools. Deliberately invalid flattened `subprograms.h` and
  `native_storage_debug.h` in the reused build root are not consumed. The
  unified recipe's own freshly compiled lifter also passes the native suite.

The full unified preparation and its logs are recorded under
`results/p-frontier-20261006.tar.gz`. This is compiler-build evidence, not a
new execution claim. Latest P matching real-KVM result remains **791 compiled /
22 admitted /21 composed running**, from
`results/p-string-stores-20261006.tar.gz`; this preparation repair claims
**+0 compiled /+0 admitted /+0 running** beyond that measured result.
No kernel, verifier, authority or bytecode changes.

M2's subsequent rerun of the earlier `8e9a023f` recipe reports **790 /22 /21**
(`results/m2-unified-8e9a-20261006/report/summary.json`). That recipe predates
the STOS landing; it does not rerun this preparation repair.

## Frontier inspected

The 14 CX-output first failures in that measured cohort include REP MOVSB
inside an alternative plus `__ex_table` fault convention. Their exception and
section semantics must be lowered by U before a plain instruction lift is
valid. The sampled SP failures contain CALL64pcrel32 to a register-preserving
native scheduling thunk. Translating them requires its callee ABI and effect;
removing the call merely because SP is unchanged would lose scheduling.
Neither is treated as a missing BPF exit.

Of 12 bounds/loop first failures, only `__dequeue_entity` and
`vma_interval_tree_remove` report infinite loops. The remaining ten report
pointer bounds or memory-argument access failures. The original assigned 109
terminal cases have no missing-exit diagnostic; see
[TERMINAL-ENDPOINTS.md](TERMINAL-ENDPOINTS.md). Generic return insertion cannot
repair these access and authority failures.
