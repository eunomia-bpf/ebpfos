# A simpler word-index guard costs more to verify

The new question is guard normalization in the remaining finite bitmap loop
of `do_compute_shiftstate`. WK `184705Z` records `loop_bound` on 841
overlapping BusyBox paths. The earlier selective-cut prototype already
measures retaining this loop. Here both forms have the same outer cut,
source operations, SSA forwarding, 27-word record and suspension points.
Only the guard's two LLVM comparison operands change.

The C++ rule matches an induction PHI with one latch and an increment of one.
LLVM LazyValueInfo, with undef disallowed at the outside predecessor, gives
initial word-index range [0,4). The header's original unsigned guard compares
`next << 6` with 256; its true successor dominates the latch. Inductively the
PHI stays below 4, next is 1–4 and shifting it cannot overflow 64 bits.
Therefore `next < 4` has exactly the same truth value at every reachable
iteration. The pass replaces the predicate's operands, adding no check,
wrap flag, range hint, counter or unrolling. The shifted value and all its
other uses remain. Unknown ranges or unsuitable CFG/arithmetic refuse the
rewrite. This is a static argument, not a bound inferred from test inputs.

`results/proto-keyboard-guard-20261014-preflight/` retains successful
preparation and the [0,4) analysis, no guest. The first full pair in
`results/proto-keyboard-guard-20261014-01/` retains frozen C++/runner/headers,
selected source and lowered bitcode/IR, objects, build commands, separate
native/BPF KVM streams, native access oracle, verifier logs, cases and all
records. Both guests and the first report pass without repair. Native and
BPF executable sections match preflight; the scaled-guard control also
matches the prior outer-only object in
`results/proto-keyboard-select-20261014-02/`. The report confirms that the
function IR differs only in the two existing comparison operands.

Source inputs are the small original canonical extraction and existing
MC/count lowering in `results/proto-keyboard-shift-20261013-01/`. Native
retains the original helper call and actual bit-count instruction. Both
four-vCPU/1-GiB guests use Linux 7.1.8 #6, Ubuntu Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This image includes the approved generic typed-store/global-argument
extensions, not pristine upstream. LLVM/BPF is 18.1.3/v3, syscall entry.
The uncut form reaches 1,000,001 processed instructions: its private-reader
failure is complexity, distinct from the historical WK loop label.

All 5,376 native originals and observation clones agree with the source
model. All 10,752 compiled comparisons preserve 544,780 source accesses and
176,264 writes, zero errors. Each form retains 59,856 pending returns,
maximum 256, and 5,376 completions. All 130,464 snapshots form 65,232 equal
pairs across 256 backing words and four controls, without phase normalization.
Independent native-write replay checks every returned source image; saved
spill words are compared pairwise, not independently modeled. The source
check covers one-time initialization, table sampling, ignored/matching
symbols, caps-shift conversion and byte-counter wrap. These finite fixtures
are differential evidence, not a general source-equivalence proof.

Both actual steps/readers/writers have named independent admission at the
unchanged 1,000,000 processed-instruction limit. Normalization increases
proof work 8,740->11,773, total states 812->1,066, peak states 105->112 and
maximum states per instruction 4->5. BPF slots rise 387->389 and JIT bytes
1,885->1,897. Backend stack stays 24 bytes, record 216 bytes and map 55,328
bytes. All four record-load and 32 store sites, including 29 saved-field
stores, remain identical in location. The simpler source guard is no proof
or code improvement here; keep the scaled guard. No individual cost cause
or runtime timing is measured, and no original WK admission gain is claimed.

The README records the induction conditions, source edges, saved fields and
resume path for U. Live source typing, lock/lifetime preservation, general
private-record alias/effect inference and compiled runtime resumption remain
open. No new machine rule, KOperation, native registration, product change
or whole-image batch is added. Raw is compressed, including large payloads
before serial transfer; `.gz.gz` needs two decompressions. No canonical
IR/BTF/image is copied, both temporary workspaces are removed and no workstream
`.build` tree is created. [Measurements](measurements.csv),
[guard proof](guard-proof.csv), [records](record-audit.csv),
[boundaries](boundaries.csv) and [attempts](attempts.csv) are produced by
[extract.py](extract.py); each CSV is below 1 MB.
