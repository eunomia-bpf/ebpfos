# Measured next-present iterator

Compressed raw `results/proto-xas-find-20261013-02/` retains the selected
canonical closure, unchanged generic split, native/BPF objects, complete named
verifier logs and separate KVM commands/serial output. Preflight retains its
single recursive source extraction. Canonical IR/BTF/image remain in place.
The compiler and actual diagnostic image are identified in the README; this
image differs from WK's L1 verifier. The corrected pair has no controller
errors or kernel warnings.

The first run `-01/` completes 486 original calls and observation calls, with
matching original/clone results and final images. Its point-search model
fails in 128 restart cases because the inherited conflict fixture sets
`xa_shift` to root height. That input asks the initial load to stop at a
higher node. Native exits 3, and compiled execution remains unlaunched.
[initial-native.csv](initial-native.csv) preserves every case. Run `-02/`
initializes ordinary point search with shift zero and runs both fresh guests.
[code-comparison.csv](code-comparison.csv) checks byte-identical executable
source/relocation sections across attempts; only fixture initialization changes.
No failed result is replaced with a guessed admission or comparison.

All 486 corrected originals match an independent occupancy/max model. Their
observation clones match the originals' exact final images. Both admitted
compiled forms match native across 972 comparisons and 207,468 ordered
accesses: 107,088 reads and 100,380 writes. Writes affect only `xa_index`,
`xa_offset` and `xa_node`. Each controller return compares its complete
input image to replay of the actual native write prefix, including partial
index/node/slot updates. Result sentinels stay unchanged while pending;
complete and invalid re-entry preserve the full record and field image.
[writes.csv](writes.csv) extracts counts per source field.

The uncut form retains all three loops and rejects after 220 processed
instructions. Step/group independently admit at 997/1,060, with 653/716 BPF
slots and 3,541/3,826 JIT bytes. Each cut returns and resumes through real
entries in the single-step form; grouping reduces 24,156 pending returns to
1,420. The 544-byte full-width record has 38 cross-block values, 17 PHIs and
seven generated PHI reloads. Its report describes that existing representation
without changing it. A static mapping of each cell is supplied for U.

The canonical IR lacks the current C text's sibling-skipping branch. Fixtures
therefore test this exact source configuration, including the returned value
and retry representations. Stable private trees do not establish concurrent
writer behavior, live pointer authority/lifetime, locking or same-context
compiled re-entry. This is a compiler control-flow/effect result, not a product
admission gain or BusyBox execution. No source cap, new low-level operation,
native-set entry, verifier change or whole-image run is introduced.
