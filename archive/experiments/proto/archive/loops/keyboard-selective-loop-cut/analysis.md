# One remaining loop, fewer returns, more proof work

The question is whether the selected-key loop in `do_compute_shiftstate`
needs a separate suspension inside `_find_next_bit`'s source-bounded search.
WK `184705Z` records `loop_bound` on 841 overlapping BusyBox paths. Existing
READMEs already measure cutting both loops and a different load-only bitmap
caller bound. This experiment measures selective cutting in the actual
keyboard caller, with source writes and identical SSA load forwarding in
both forms. It claims no original WK admission or closure gain.

C++ retains the sampled key-table pointer, accumulated shift mask and next
key at the outer cut. The inner search starts only below bit 256, indexes
four 64-bit words and checks before each following read. Preserve that loop
and its index in SSA; add no counter, source cap or unrolling. The source's
one-time clears, table sample, key-symbol operations and byte-counter wrap
stay intact. All 27 record cells remain. Only the inner resume phase and
its phase store disappear. The README records both edges and every field.

Inputs are the retained small selected source and already MC/count-lowered
module in `results/proto-keyboard-shift-20261013-01/`. Native keeps the actual
original helper/instruction. No canonical IR, BTF or image is copied; no new
machine lowering, KOperation, native registration or product rule is added.
Python orchestrates/reports; transformations and controller are C++.

`results/proto-keyboard-select-20261014-preflight/` has successful preparation,
no KVM. In `results/proto-keyboard-select-20261014-01/`, native completes,
but serial transfer of the compiled output exceeds 240 seconds. The uncut
verbose verifier log alone is 67,108,863 bytes. Partial gzip/base64/tar
recovery, excluding the timeout trailer, retains controller rc 0, verdict
10,752 cases/two admitted/zero errors and complete named step logs; it does
not recover the full case/record archive. The first unfiltered partial
base64 diagnostic rejected padding; filtering complete base64 lines reads
the same partial serial. No complete execution extract is credited to it.

`results/proto-keyboard-select-20261014-02/` retains the final frozen sources,
selected bitcode/IR, emitted objects, commands, complete separate KVM streams,
native oracle, cases and all records. Only uncut log verbosity changes 6->4,
and transport timeout 240->600 seconds. Verifier budgets remain unchanged.
All native `.text` and BPF `.text`/`syscall` bytes match both earlier stages.
The first full record report passes. An expanded host audit then incorrectly
expects 32/31 store sites; the correct counts are 33/32, including completion's
result plus phase stores and two/one pending blocks. Its failed script/log
are retained as `extract-site-assertion.py.gz` and
`report-site-assertion.log.gz`; correcting the assertion changes no execution.

Both four-vCPU/1-GiB guests use Linux 7.1.8 #6, Ubuntu Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes approved generic checker extensions, not pristine upstream.
LLVM/BPF is 18.1.3/v3. The uncut form reaches 1,000,001 processed instructions,
not the historical WK loop classification. The actual steps/readers/writers
have named independent checks, limit 1,000,000 unchanged.

All 5,376 originals and observation clones agree with the source model;
10,752 native/BPF comparisons preserve 544,780 access events and 176,264
writes, zero errors. Every returned source image matches native-write replay.
All 65,232 shared-boundary record pairs match across 256 backing words and
four controls, normalizing only done phase 3 versus 2. Total snapshots are
139,776, including 9,312 inner-cut records with no matching suspension in the
other form. Internal spills are compared pairwise, not independently modeled.
The source/model comparisons are bounded fixture evidence, not a general
source-equivalence proof or live keyboard-lock/lifetime validation.

Pending returns fall 69,168->59,856; maximum stays 256. Proof work rises
1,963->8,740, total states 172->812 and peak states 69->105. BPF slots fall
393->387, JIT bytes 1,913->1,885, and backend stack rises 16->24 bytes.
The 216-byte record and 55,328-byte map stay fixed. IR loads fall 7->4 and
stores 33->32; all 29 spill-store positions match. This gives U a valid
single-cut shape and a measured proof-cost/re-entry tradeoff, with no timing
claim. General loop selection and private-state alias/effect inference remain
open. [Measurements](measurements.csv), [records](record-audit.csv),
[boundaries](boundaries.csv), [accesses](record-accesses.csv) and
[attempts](attempts.csv) are extracted by [extract.py](extract.py); each CSV is
below 1 MB. Raw is compressed, with large guest payloads compressed before
transfer; `.gz.gz` needs two decompressions. Both final temporary workspaces
are removed and no workstream `.build` tree is created.
