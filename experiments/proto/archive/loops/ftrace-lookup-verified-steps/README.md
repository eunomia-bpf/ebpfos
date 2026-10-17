# Returning steps for the real ftrace hash lookup

**Question.** Can a generic backedge cut admit `ftrace_lookup_ip`'s linked
bucket walk, preserving its returned entry and read order without a chain
length cap or a verifier budget change?

**Setup.** Extract the actual Linux function from prepared WK IR and reuse
the parser prototype's C++ LLVM loop cut. One or sixteen finite calls run per
entry. Separate native and stock-JIT KVM guests test 368 private-table lookups,
including chains of 2,048 entries and first/middle/last/duplicate matches.

**Result.** Unsplit rejects for an infinite loop after 76 processed
instructions. The primitive and sixteen-call group verify independently.
All 736 compiled comparisons match the original Linux function's returned
entry identity and the native observation clone's read order. All 66,018
compiled reads match; inputs remain unchanged and all error counts are zero.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 143 / 722 | 235 / 16 | 15,651 |
| 16 | 206 / 1,007 | 304 / 23 | 935 |

**What it teaches.** A returning boundary handles this unrestricted pointer
walk with a 96-byte continuation record. The hash's `count` is an emptiness
test, not a valid loop bound: four diagnostic cases with count one still
complete 17-/2,048-entry walks. Returning the same matching entry matters
when duplicate keys exist. Source pointer reads remain diagnostic nofault
reads; typed source memory, RCU lifetime and compiled re-entry remain open.
No cycle result, WK gain or live ftrace execution is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native results](native.csv), [attempt](attempts.csv).
Raw: `results/proto-ftrace-lookup-verified-steps-20261011-01/`. The first build
and both guests pass; the expected unsplit refusal is retained. Raw is
compressed; canonical IR and the guest image are read in place.

```sh
python3 experiments/proto/archive/loops/ftrace-lookup-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/ftrace-lookup-verified-steps/extract.py --raw results/<fresh-run>
```

Paths to the prepared module, existing image and libbpf archive are in
`run.py`. C++ transforms LLVM and controls libbpf; Python orchestrates runs
and extracts data. C fixture code only logs diagnostic source reads.
