# Copy a packed continuation with an independently verified function

**Question.** Can compiled BPF code copy the packed continuation between two
maps, replacing the controller's native copy while retaining source pointers,
results and byte-read order?

**Setup.** A C++ LLVM transformation emits a global, non-inlined function with
two 80-byte record arguments, null checks and a constant-size copy. A small BPF
entry looks up the source and destination maps and calls it. Compare this with
a native controller copy after each pending step; both forms alternate maps
and resume from the destination. Check all 80 copied bytes before resuming,
including five padding bytes initialized to `0x5a`. The controller does not
write the active record between resumes. Fresh, separate native Linux and
stock-verifier/JIT KVM guests run 1,961 inputs at one/sixteen step calls per
entry. Only the named `strpbrk` leaf is extracted; no product or kernel change.

**Result.** The copy verifies independently with two `mem_or_null(sz=80)`
arguments and unchanged limits. Its emitted body has ten word loads and ten
word stores, no loop or stack use. The copy entry plus function has **91 loaded
BPF slots, 432 JIT bytes and 78 processed instructions** at both quanta.
The loop entry remains 181/244 slots, 910/1,195 JIT bytes and 256/319 processed
instructions.

All **486,761 BPF copies** reproduce all 80 source bytes: 458,425 single-step
and 28,336 grouped handoffs. Their paired native copies also pass. All
**7,844 comparisons** retain the separate Linux pointer results, both source
arrays and **1,854,280 ordered byte reads**, zero errors. All 989,210 address
comparisons and 997,054 inactive-record checks pass. The first attempt stopped
in libbpf on an unrecognized section name; the copy was not submitted then.
Both attempts and the corrected reporting assertion are retained in the analysis.

**What it teaches.** A fixed private continuation can be copied by an
independently verified compiled function without reconstructing its encoded
source addresses. Real argument bounds and alignment suffice for this copy.
Native code still invokes the copy entry, invalidates the old record and
re-enters the step. This measures the copy primitive; source-pointer lifetime,
CPU/context retention, a compiled runtime and copy latency remain open.

[Analysis](analysis.md), [compiler measurements](measurements.csv),
[execution counts](execution.csv), [native-copy comparisons](native-copy-cases.csv),
[BPF-copy comparisons](bpf-copy-cases.csv), [Linux controls](native.csv),
[actual BTF fields](btf-fields.csv), [map allocations](allocations.csv) and
[attempts](attempts.csv).
Compressed raw: `results/proto-continuation-compiled-copy-20261012-01/`
and `results/proto-continuation-compiled-copy-20261012-02/`.

```sh
python3 experiments/proto/archive/loops/continuation-compiled-copy/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-compiled-copy/extract.py \
  --raw results/proto-continuation-compiled-copy-20261012-02 \
  --failed-raw results/proto-continuation-compiled-copy-20261012-01
```

Next compiler question: can one compiled entry perform the pending step,
copy and old-record invalidation before yielding, preserving pointer results
and read order while removing the separate controller copy invocation?
