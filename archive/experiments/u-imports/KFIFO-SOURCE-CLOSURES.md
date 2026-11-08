# Original FIFO constructor and borrowed-buffer consumers — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**4 compiled / 4 stock admitted / 4 running**, one complete private closure:
`__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek`.
Separate four-vCPU native/BPF KVM guests match **1,024 input/post-state pairs**;
a fresh load of the exact object in the canonical image also passes.
This is borrowed storage and source writes, not allocation/ownership transfer.

Follow-up: [finite constructor bounds](KFIFO-BOUNDS-CLOSURES.md) preserve the
same four-body result with 32-byte backing; the 16-byte case still rejects.
The 64-byte round and its evidence below remain the original result.

All four bodies are extracted unchanged from the saved `2d3e88d9f` LLVM18.1.3
whole-program IR. Their direct graph contains no external implementation.
The existing MC lifter lowers the constructor's BSR and expands the six
nonvolatile dynamic copies into visible LLVM byte loops. Empty memory-clobber
barriers and original cursor writes stay. No native import, registration,
argument helper, bytecode patch or verifier change is used.

C++ write analysis now declares byte stores through a simple loaded pointer
field of the formal's exact BTF record. Only void/byte pointees and byte GEPs
are supported; no payload extent or ownership is inferred. The 13 records are
six scalar field writes, one typed pointer-argument store, two stores through
the borrowed `data` field and four raw byte-output stores.

Ordinary LLVM inlining places a private constructor's complete body into its
actual caller stack frame when its declared destination and borrowed source
are different arguments. Standard function-attribute inference supplies
nonrecursion; original field/debug declarations remain on cloned writes.
Loaded BTF contains all three consumers plus the fixture driver/observer;
51 surviving source instruction scopes establish the inlined constructor.
Five JIT functions /2,559 bytes include the fixture functions, not a separate
JIT constructor.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-kfifo-source-closures-20261007/repeat`, `results/u-kfifo-source-closures-20261007/repeat/native-kvm.log`, `results/u-kfifo-source-closures-20261007/repeat/bpf-kvm.log`, [results/u-kfifo-source-closures-20261007.tar.gz](../../results/u-kfifo-source-closures-20261007.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#kfifo-source-closures).
