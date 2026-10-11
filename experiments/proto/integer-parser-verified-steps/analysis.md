# Parser control-flow result

The retained run `results/proto-integer-parser-verified-steps-20261011-03/`
answers the leading core loop/complexity question without another execution.
Its frozen `shape.cpp.gz`, `control.cpp.gz`, `cases.h.gz` and `run.py.gz` match
the published source byte for byte. Native and compiled `control.rc.gz` are
zero. Both guests report Linux 7.1.8 `b809cfaaf37b-dirty`, GCC 13.3.0 build
#63, October 3; this is the existing diagnostic kernel with the stock verifier,
not WK's current L1 image. The command records identify KVM, four CPUs,
1 GiB and the exact existing image hash. LLVM is 18.1.3, BPF v3.

WK `175901` records `_parse_integer_limit` as the leading selected
verifier-limit/loop-bound blocker: 12,390 compiled callers in the recorded
graph. The adjacent priority CSV preserves the top twenty names. Counts
overlap and include other blocking dependencies; they are not an isolated
gain prediction. The source comes from WK `210138`'s prepared IR and is
compiled separately for native execution, preserving its actual arithmetic.

The transformation uses LLVM loop and dominance information rather than a
source-text rewrite. It demotes PHIs and cross-block values, including the
exit values, then redirects the latch to store a resumption phase and return
pending. Resume dispatch enters the original header. Complete returns save
the source result and mark the record complete. Grouping repeats the same
step until completion or its chosen quantum. There is no input-length cap;
userspace re-enters until the original source exits. Thirty-three 64-bit
record slots include captured arguments, completion state and twenty-seven
spill slots. This is intentionally a simple cut, not minimal liveness packing.

| Calls per entry | BPF slots / JIT bytes | Processed instructions | States | Pending returns | Completed comparisons |
|---:|---:|---:|---:|---:|---:|
| 1 | 174 / 969 | 217 | 11 | 21,820 | 544 |
| 4 | 189 / 1,050 | 963 | 47 | 5,369 | 544 |
| 16 | 237 / 1,254 | 3,783 | 179 | 1,302 | 544 |

The unsplit control rejects with `The sequence of 8193 jumps is too complex.`
after 70,500 processed instructions. Its output size is unavailable from the
failed-load info query; CSV zeros are missing measurements, not zero code.
All work limits remain 1,000,000. The one-step body is checked in entry
context; its log has no named independent global-function success. The
four-/sixteen-step groups do have those successes, with the primitive checked
in their caller context. None of these outcomes admits the original WK root.

All 544 native outputs also match an independent 128-bit arithmetic model.
Inputs include empty/invalid digits, bases 2–16, limit zero, finite and
UINT64_MAX limits, 64-bit overflow and strings up to 4,095 bytes. The compiled
run makes 33,387 test-run calls, including two additional complete/invalid-phase
checks for every comparison. All result, input-byte, helper-read, repeated-done,
invalid-phase and test-run errors are zero. No cycle measurement is claimed.

The byte-load transport calls `bpf_probe_read_kernel`; carried addresses are
scalars. On these valid mapped inputs it records no read error, but it cannot
prove the original Linux pointer contract or preserve arbitrary fault
behavior. Output storage is the continuation record. Re-entry is a userspace
test driver; CPU, IRQ, lock and lifetime preservation by a compiled kernel
runtime remains open. The result isolates a useful compiler cut and its
cost, not an all-input semantic proof or closure-complete kernel function.

Attempt `-01` completed native execution but failed before compiled execution:
its guest transport did not create a nested `objects/` parent. Attempt `-02`
completed the same 1,632 comparisons. Attempt `-03` repeats that setup and
adds the ranked failure capture; it is the single reported measurement, not
an additional independent sample. Their compressed raw is retained honestly;
no budget, verifier, kernel or product compiler file changes.
