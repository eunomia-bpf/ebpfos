# Measured answer

The unchanged generic cut admits the actual `__resolve_freq` caller after
ordinary inlining of its real unsorted-search callee. Eight source backedges
become finite returning steps, independently verified at 1,906 processed
instructions; the sixteen-step global group needs 1,969. Unsplit rejects at
8,193 pending jumps after 90,110 processed instructions. Limits remain
1,000,000; the frame has 140 words/1,120 bytes and 134 source spills.

Separate native/eBPF KVM completes 3,270 original calls and 6,540 transformed
comparisons, zero errors. An independent candidate-ranking model agrees with
original and observed native result, selected index and cached target. All
361,834 ordered reads/writes and every pending prefix match; complete source
bytes equal native after completion. Pending returns retain both old cache
fields and the result sentinel. Done/invalid-phase calls preserve all bytes.

Native histories recover phase counts
**451 / 14,653 / 12,270 / 14,637 / 12,262 / 14,639 / 12,264 / 34,260**.
Every single-step count matches its exact source edge. Grouped pending counts
equal the total taken backedges divided by sixteen. All six sorted searches,
the unsorted helper and outer efficiency retry execute. NULL tables complete
after one read without output stores; other calls make exactly two cache
stores in source order. Maximum pending counts are 515/32.

The useful compiler distinction is between cursor advancement and a complete
search restart with filtering disabled. The restart uses the captured table,
sorting and relation while resetting the scan's candidate. Selected index
and clamped target publish only after all searches finish, then the source
reads its selected frequency. Sorted and unsorted closest-mode tie behavior
differs and is preserved. The [README](README.md),
[boundaries.csv](boundaries.csv) and [saved-state.csv](saved-state.csv)
give the eight exact edges and saved words for U. This containing caller is
distinct from the earlier measured unsorted leaf; original WK gain is zero.

Raw compressed evidence is under
`results/proto-frequency-resolution-20261013-preflight/` (two-function source
extraction and source policy offsets, no KVM) and
`results/proto-frequency-resolution-20261013-01/` (frozen C++/reader/controller,
LLVM/BPF/native objects, owned KVM commands, image/compiler identities,
both serial outputs, original oracle histories, three verifier logs and all
comparisons). The first builds, pair and extraction succeed; no failed guest
or repaired measurement. [measurements.csv](measurements.csv),
[cases.csv](cases.csv), [native.csv](native.csv),
[native-edges.csv](native-edges.csv) and [attempts.csv](attempts.csv)
are each below 1 MB.

The existing image is dirty GCC 13.3.0 Linux 7.1.8 #63, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
different from WK's current L1 image. LLVM is 18.1.3/BPF v3. No new KOperation,
native registration, product pass or verifier change is used. Private checked
read/write functions and fixture re-entry leave live policy-object admission,
concurrent mutation and compiled runtime completion open. This is not a
CPU-frequency change or a live BusyBox execution gain.
