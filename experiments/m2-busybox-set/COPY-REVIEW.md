# Original copy closure review — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**92/21,462 configured-image functions confirmed closure-complete (0.4287%),
in checked private caller contexts.** One new root, `memcpy_orig`, joins the
repeated `memset_orig` in a distinct selection. The50 selections have79,936
separately run native/BPF pairs with zero differences. Wrapper callers,
complete subsystem admissions, concurrent switches and two-view tests receive
no additional credit.

The frozen C++ LLVM MC compiler at48e6f072 decodes the original image-matching
271-byte/78-instruction copy and172-byte/48-instruction fill. Both are retained
as ordinary compiled subprograms. Generic private-call address projections,
guarded narrow/full-width identities and coupled pointer/count recurrences
preserve the source accesses and loop conditions. Standard LLVM code generation
retains scalar-derived addressing with `-disable-lsr`. No verifier rule,
budget, bytecode postprocessing or external native callee is introduced.

The committed driver and C++ replay reproduce initial driver IR, both lifted
bodies, final IR and the **complete original ELF object byte-for-byte**. The
native oracle also reproduces byte-for-byte; it links the original assembly
objects after exposing only their local entry symbols. A virtual-file overlay
preserves the recorded driver source path without touching shared files.

| Artifact | SHA-256 |
| --- | --- |
| Both lifted original bodies and driver | `016e053c4a16253e420c318b3c631723395f106e40d9dc76402bfc44efad1213` |
| Final bitcode | `83b5b082a9ccda207771bff4c01cc5391db2d658e285f8685e875f45d6c6364a` |
| BPF object | `946084c3e5c0f822a75e9152b4451f17d8e1ba203206a46f5c54c2f60423957b` |
| Native source oracle | `54e5edd8f8a7ad33510cc7df7b79687c2cecc5c43f5500aa1fba41647de4c288` |

Actual loaded BTF/FUNC records retain the driver and both source bodies in
one program. Fresh canonical four-vCPU admission processes6,350 instructions
at the unchanged1,000,000 limit, with maximum/total/peak states4/143/76 and
3,367 JIT bytes. The fresh canonical execution attempt then returns
`-EOPNOTSUPP` (`-524`) before case0: that image does not implement the syscall
program test-run operation. Its successful admission and failed execution logs
are both retained; zero BPF execution cases are attributed to that attempt.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw path: `results/m2-copy-round-20261007.tar.gz` (retired after publication). The [preserved analysis and CSV extracts](../../archive/history/data/m2-copy-round-20261007.tar.gz.md) retain its historical observations.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#copy-review).
