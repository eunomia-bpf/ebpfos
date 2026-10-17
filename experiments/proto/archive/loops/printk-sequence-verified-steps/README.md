# Returning steps for the printk sequence retry

**Question.** Can a generic compiler cut admit `prb_next_reserve_seq`'s retry
loop, retaining its real descriptor validation and complete result under
unchanged stock verifier limits?

**Setup.** Extract the actual root and its two validation functions from the
prepared WK module. A C++ LLVM pass inlines those functions, retains their
bounded 16-byte copy loop, and turns the outer retry backedge into a pending
return. One or sixteen calls run per entry. Separate native and stock-JIT KVM
guests exercise 160 controlled descriptor histories.

**Result.** The unsplit reader rejects for an infinite loop. The primitive
and sixteen-call group verify independently. The returning forms complete
320 comparisons, preserving results, all 57,806 source reads
and final fixture contents, with zero errors. The separate native guest runs
the uninstrumented Linux function on 100 stable inputs; 60 retry histories
use a native observation clone to stage writes at the actual source reads.
The continuation record uses 112 bytes, including local descriptor storage.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 385 / 1,832 | 693 / 43 | 1,245 |
| 16 | 448 / 2,117 | 756 / 51 | 75 |

**What it teaches.** Cut the unbounded retry and keep the small bounded copy
in ordinary SSA form. Recompute record-relative addresses from the typed
record argument, preserve the head value captured within each attempt, and
reload the finalized sequence on each retry. This answers the selected loop
question; live printk publication, SMP ordering, source pointer lifetime and
the compiled re-entry runtime remain open. No WK gain or cycle result is
claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations](native.csv), [all attempts](attempts.csv).
Raw: `results/proto-printk-sequence-verified-steps-20261011-06/`, with earlier
attempts `-01` through `-05`. Raw outputs are compressed; canonical IR and
the guest image are read in place.

```sh
python3 experiments/proto/archive/loops/printk-sequence-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/printk-sequence-verified-steps/extract.py --raw results/<fresh-run>
```

The paths to the prepared module, existing image and libbpf archive are in
`run.py`. C++ transforms LLVM and controls libbpf; Python orchestrates guests
and extracts tables. The C source is diagnostic fixture code.
