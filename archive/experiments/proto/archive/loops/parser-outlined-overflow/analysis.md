# A scalar arithmetic function reduces proof work while code grows

The new question outlines `_parse_integer_limit`'s finite overflow block
before its already measured loop cut. WK selection evidence changes over
time: `175901Z` rejects for verifier complexity, historical BusyBox coverage
counts 841 overlapping paths, `184705Z` admits the body, and the latest
completed scoped caller is unchecked on 243 paths. The initial selection
assertion stops before compiler/KVM because it wrongly requires the later
worklist still to reject. All states are retained in priority.csv; this is
an outlining measurement on a historical blocker, not a current WK repair.

C++ identifies the sole unsigned-division block `.bb.8`: XOR, division,
comparison, OR and select, with four scalar live-ins and one i32 live-out.
It copies these operations into `parser_overflow_count(u64 digit, u64 base,
u64 accumulator, u32 count) -> u32`, a global noinline function with matching
BTF/debug types. The caller's existing digit/base and accumulator>=2^60
conditions remain. The helper returns the whole sticky count/overflow word;
the caller still performs the count increment and accumulator update.
Outlining also replaces two count-cell reads with one passed SSA value.
No separate attribution to boundary creation versus load reuse is inferred.

The sole cut remains `.bb.9 -> .bb.2`, after a valid digit and the retained
nonzero remaining-limit test. Predecessor copies 10->21, 19->22, 18->23 and
20->24 save remaining count, count/flag, accumulator and pointer. Exit copies
18->27 and 19->28 remain before the branch. Resume reads the next byte using
these header cells and captured base; it never captures arguments again.
The final source-limit exit completes without another empty resume. Both
output sentinels remain unchanged until completion. The 33-word /264-byte
record and all store positions remain unchanged; the README gives every cell.

Compressed raw roots are
`results/proto-parser-overflow-20261014-preflight/`, `-preflight-02/` and
`-01/`. The first retains the selection assertion and frozen inputs, no
compiler or KVM. The second retains the first successful actual preparation.
The third retains the full first native/BPF KVM pair, frozen construction
files and shared cut/case dependencies, selected IR/objects, commands,
image/CPU facts, serial/results, read oracle, checker logs and every returned
record. First actual preparation, KVM pair and report pass. All native/BPF
executable sections match preparation; final report source/log are frozen.
Double `.gz.gz` payloads need two decompressions.

Separate four-vCPU, 1-GiB KVM boots reuse Linux 7.1.8 #6, Clang/LLD 18.1.3,
SHA256 `2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
This contains the approved generic checker extensions, with analyses and
budgets unchanged. LLVM/BPF is 18.1.3/v3. Historical recipes differ. The
private uncut fixture rejects at 8,193 jumps /65,570 processed instructions;
step, reader and new helper have named independent success at the unchanged
1,000,000 processed limit. No original caller closure or BusyBox boot is run.

All 1,232 originals, observation clones and independent wide-arithmetic
answers agree. All 2,464 BPF comparisons preserve answers, 59,870 ordered
reads and immutable inputs, zero errors. Each form has 28,816 pending returns,
maximum 4,095. All 60,096 snapshots match independent source-based models of
all 128 backing words and two controls; all 30,048 paired records also agree
exactly. The model follows native bytes, source arithmetic and predecessor
stores, not emitted IR. Outputs remain sentinels while pending. Completed/
invalid-phase re-entry preserves the entire fixture. Histories cover 1,620
source overflow-region visits per form, 20 overflowing cases, 17 with later
sticky-flag updates, and safe high-accumulator comparisons. Region visits
are derived source counts, not helper-call instrumentation.

The tradeoff is proof work 272->247, BPF slots 191->194 and JIT bytes
1044->1075. Total/peak states remain 12, backend stack zero, record264 bytes
and map74768 bytes. IR loads fall 51->50; stores stay43 including the source
output. Small scalar outlining can reduce total proof work while growing
code. No runtime-speed or new admission claim follows from this measurement.

Finite cases provide preservation evidence, not proof for every input.
Source/output aliasing, typed live objects/lifetime and compiled runtime
resumption remain open. No native registration, KOperation, product/kernel
change or whole-image batch. Python orchestrates/reports; C++ transforms LLVM
and controls libbpf. Canonical IR, BTF and images are not copied. All selected
workspaces are removed; no workstream build tree exists. [Measurements](measurements.csv),
[exact inputs](outline-inputs.csv), [operations](outline-operations.csv),
[boundaries](boundaries.csv), [record audit](record-audit.csv),
[priority](priority.csv) and [attempts](attempts.csv) accompany [extract.py](extract.py);
each CSV is below 1 MB.
