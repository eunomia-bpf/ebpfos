# Complete a pending handoff inside one compiled entry

**Question.** Can one compiled entry run the pending step, copy its packed
record and invalidate the old record before returning, preserving Linux
pointer results and read order while removing the separate copy invocation?

**Setup.** The C++ LLVM prototype combines the existing entry with a call to
the independently verified 80-byte copy. On pending, it looks up the other
record map, copies, marks the source phase invalid, then selects the destination.
Completed/invalid returns do not hand off. Compare separate step/copy entries
and controller invalidation with this combined entry, using the same loaded
step/copy bodies. Both controls mark only the old phase invalid, retaining its
payload for byte comparison. Fresh separate native Linux and stock-verifier/JIT
KVM guests run 1,961 inputs at one/sixteen steps per entry. Only the named
`strpbrk` leaf is extracted. No product or kernel change.

**Result.** Both combined forms admit with unchanged limits; step, reader,
copy and group verify independently where present.

| Steps per entry | Combined BPF slots | JIT bytes | Processed instructions |
|---|---:|---:|---:|
| 1 | 260 | 1,296 | 403 |
| 16 | 323 | 1,581 | 466 |

All **7,844 comparisons** preserve the separate Linux pointer results, both
source arrays and **1,854,280 ordered byte reads**, zero errors. The combined
form completes **486,761 copies, invalidations and selector changes** inside
its step entries. It removes that many separate copy entries and controller
invalidation writes: **985,288→498,527 BPF test-run entries** across the two
quanta. All 80-byte comparisons, 989,210 address comparisons and 997,054
inactive-record checks pass. Builds, guests and extraction pass on the first
attempt.

**What it teaches.** A pending branch can perform a checked copy, phase
invalidation and destination selection before yielding. Combining entries adds
65 processed instructions over the sum of separate checks, while the combined
loaded code is 14 slots/58 JIT bytes smaller than the two separate programs.
Entry counts are measured; no latency or cycle saving follows. Native code
still initializes the fixture, resets diagnostics and invokes the next entry.
Source-pointer lifetime, CPU/context retention across entries and a complete
compiled runtime remain open.

[Analysis](analysis.md), [compiler measurements](measurements.csv),
[execution counts](execution.csv), [separate-entry cases](separate-cases.csv),
[combined-entry cases](joined-cases.csv), [Linux controls](native.csv),
[actual BTF fields](btf-fields.csv), [map allocations](allocations.csv) and
[attempt](attempts.csv).
Compressed raw: `results/proto-continuation-compiled-handoff-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-compiled-handoff/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-compiled-handoff/extract.py \
  --raw results/proto-continuation-compiled-handoff-20261012-01
```

Next compiler question: can a bounded compiled outer loop repeat several
of these record handoffs before yielding, with unchanged verifier limits and
source behavior, retaining pending progress for longer Linux loops?
