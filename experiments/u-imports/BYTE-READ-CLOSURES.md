# Private byte-stream and cursor closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The transitional removal remains delivered by `a2df0567`; its
[inventory and build results](../../archive/history/2026-10-06-transitional-removal.md)
remain the removal record. This step extends the
[field-write design](../../docs/idioms/kernel-writes.md) with an explicit byte
view of a source `void *`, exercised in a closed private caller context.
It adds no native binding, argument helper or kernel change.

`write_contract.cpp` declares an existing non-atomic `i8` store from a BTF
`void *` formal only when every address-graph terminal is that same formal.
All GEPs must use byte elements in address space zero; PHIs, selects and
bitcasts retain the root. Loaded/erased/mixed roots, record projections,
larger stores and pointer representations refuse. The existing exact typed
scalar rules handle the cursor. Symbolic byte offsets retain their original
SSA expression, width and stores. This is a source-write declaration, not a
permission, inferred object layout, allocation bound or lifetime proof.
The stock verifier still checks the actual caller's storage.

The orchestration option `--memory-loops` invokes the existing C++ pass using
LLVM's standard nonvolatile dynamic memory-intrinsic expansion. One dynamic
memcpy becomes its original length-controlled byte loop. No cap, additional
bounds guard, substituted algorithm or source rewrite is introduced. The
native oracle uses the original intrinsic and source branches. Its memcpy
non-overlap precondition remains required. Code generation uses default LSR,
without the rounded-index or coupled-bound pilot options.

| Caller context / diagnostic | Compiled source bodies | Stock admitted | Running | Paired cases / differences |
| --- | ---: | ---: | ---: | --- |
| Constant available windows 0, 32, 64 | 3 | 3 | 3 | 1,024 / 0 |
| Earlier variable window `(seed >> 3) & 63` | 3 | 0 | 0 | None: 1,024 native cases, no BPF cases |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-byte-read-closures-20261007.tar.gz (record)](../../archive/history/data/u-byte-read-closures-20261007.tar.gz.md), `results/u-byte-read-closures-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-u-imports-rounds.md#byte-read-closures).
