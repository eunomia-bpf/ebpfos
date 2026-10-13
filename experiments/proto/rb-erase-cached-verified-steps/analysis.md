# Measured answer

The actual `rb_erase_cached` and ordinary inlined `rb_erase` admit as four
returning phases, independently verified at 1,388 processed instructions;
the sixteen-call group needs 1,451. Unsplit rejects its loop at instruction
34 after 58 processed instructions. The verifier limit remains 1,000,000.
The unchanged generic record has 99 words/792 bytes and 93 source spills.

Separate native/eBPF KVM passes 2,004 original removals and 4,008 transformed
comparisons. All 173,856 ordered accesses, 41,994 writes, final bytes and
partial mutation prefixes match, zero errors. Original and observed native
results satisfy the independent membership/parent/color/black-height model.
Erased-node stale fields and unassigned padding remain part of the comparison.
Single-step phase counts are 251/324/300/4,716, with maximum fourteen pending
returns. The sixteen-call group completes these cases without pending;
fourteen is an observation, not a completion cap or general bound.

One-third of plans have the correct minimum cache; the others explicitly use
the victim or NULL as a diagnostic cache. Tree links and colors remain valid,
but those two cache modes do not establish normal Linux caller contracts.
They expose the cached successor's descent/climb loops. The conditional cache
model follows the original source; it does not require a diagnostic stale
cache to become the true minimum after removing an unrelated node.

The cached successor writes before ordinary erasure. Resumption must preserve
that completed prefix, later splicing and recoloring, and must retain the
updated successor/parent or repair parent/deficient child. The
[README](README.md), [boundaries.csv](boundaries.csv) and
[saved-state.csv](saved-state.csv) record the exact edges and words for U.
Native edges were not separately instrumented; exact ordered access/write
prefixes supply the independent differential check. Original WK gain is zero.

Compressed raw:

- `results/proto-rb-erase-cached-20261013-preflight/`: failed old-linker lookup,
  current-linker extraction, canonical physical `void` definition and corrected
  source preparation. The first pointer-result expectation refuses before
  creating a leaf. Current header spelling cannot override the actual ABI.
- `results/proto-rb-erase-cached-20261013-01/`: frozen initial sources and
  missing-leaf setup failure; no KVM or verifier verdict.
- `results/proto-rb-erase-cached-20261013-02/`: corrected void-native ABI,
  frozen compiler/reader/controller, emitted IR/objects, image/compiler
  identities, owned KVM commands, both serial outputs, three verifier logs,
  full original/observed final inputs and every comparison. The original stays
  void; the returning-step wrapper's zero completion cell is diagnostic only.

[measurements.csv](measurements.csv), [cases.csv](cases.csv),
[native.csv](native.csv), [coverage.csv](coverage.csv) and
[attempts.csv](attempts.csv) are each below 1 MB. The existing dirty GCC 13.3.0
Linux 7.1.8 #63 image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
different from WK's L1 context; LLVM is 18.1.3/BPF v3. No verifier, product,
native registration or KOperation changes. Private checked storage leaves
live object typing, locks, writer authority and compiled-runtime completion
open; no live BusyBox gain or performance claim.
