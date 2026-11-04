# Pipe kernel views: source reachability and bindings

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

> P10/VIEWS work is deferred under the [current phase](../../archive/history/2026-10-25-implementation-before-organization.md#current-phase-whole-image-batch-failures-fixed-by-cluster); this census is frozen.

**Read-only candidates, not an ownership proof.** Original Linux `2d3e88d9f`, LLVM18.1.3, saved canonical linked IR/raw BTF. No type is certified to have only view-private instances. There is no admission, runtime view or KVM gain. [P10 milestone](MILESTONE.md#per-process-part-of-the-first-milestone).

The measured MC-expanded pipe envelope has 3,066 names: 2,921 defined IR bodies scanned and 145 unavailable bodies. Its 423 original indirect-call functions and opaque assembly remain open. This is the existing conservative envelope, not an exact complete subsystem closure. The census additionally scans the whole module for positive nominal/GEP users of these records outside that envelope; it does not resolve their complete call graphs.

C++ LLVM/libbpf records 728 BTF record candidates, 133 allocator-family call sites, 3,651 pointer stores and 2,873 referenced globals (1,096 mutable declarations). 2,117 pointer stores lack even a nominal destination type. Actual nonempty initializer slots and immediate switch-case calls give 793 binding candidates; they include other tables reached through the broad closure, not only pipe tables.

BTF function/global declarations provide nominal pointer hints. Pointer-field loads require a unique constant-offset candidate; unions remain ambiguous. GEP record spellings and byte sizes are candidates, not exact source identity, object bounds or ownership. Allocation-use walks follow pointer casts/GEPs and retain mixed PHI/select uses and every observed store/return/call sink; they do not prove escape absence or interprocedural ownership. Table member candidates require matching BTF/IR offsets; literal array indices and switch constants are read from LLVM, never source/header text.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [pipe-view data record](../../archive/history/data/m2-pipe-views-20261007.tar.gz.md), [results/m2-byte-read-round-20261007.tar.gz](../../results/m2-byte-read-round-20261007.tar.gz), `results/m2-pipe-views-recheck`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#views).
