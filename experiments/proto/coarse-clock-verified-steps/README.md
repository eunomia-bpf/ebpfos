# Coarse clock retries as separately verified steps

**Question.** Can the generic loop cut make Linux's
`ktime_get_coarse_real_ts64_mg` pass the verifier without bounding its retries,
while preserving its sampled floor and timestamp writes?

**Setup.** Extract the actual leaf from WK's prepared LLVM module. Reuse the
parser prototype's C++ loop cut at both the outer sequence retry and the inner
odd-sequence wait. Separate native and stock-JIT KVM guests run 294 private
clock schedules. The native observation clone follows each schedule; the
uninstrumented original runs separately on 588 stable snapshots, half with
the previously sampled floor restored and half with the current floor.

**Result.** Unsplit rejects for an infinite loop after 112 processed
instructions. Both returning forms admit with the 1,000,000-instruction limit
unchanged. All 588 JIT completions match the native observation clone's
outputs and ordered accesses: 90,660 source events, zero errors. The original
snapshot controls match their arithmetic models. A 168-byte record carries
both loops and the two timestamp cells.

| Calls per entry | BPF slots / JIT bytes | Verifier work / states | Pending returns | Pending with timestamp writes |
|---:|---:|---:|---:|---:|
| 1 | 300 / 1,660 | 436 / 37 | 38,244 | 31,692 |
| 16 | 363 / 1,945 | 501 / 46 | 2,382 | 1,974 |

**What it teaches.** A retry boundary must resume with the floor already
sampled before the loops. Sixty fresh original calls observe a newer floor
and return a different timestamp. The source also writes the timestamp
before validating the sequence: 33,666 pending returns already contain
timestamp writes. Pending status must not be treated as completion. The cut
preserves these effects without a retry cap. Concurrent memory ordering,
typed clock storage and caller output authority, execution contexts and
compiled re-entry remain open; no timing or whole-image gain is claimed.

[Analysis](analysis.md), [measurements](measurements.csv), [comparisons](cases.csv),
[native observations and snapshot controls](native.csv), [layout](layout.csv),
[attempt](attempts.csv).
Compressed raw: `results/proto-coarse-clock-verified-steps-20261012-01/`.

```sh
python3 experiments/proto/coarse-clock-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/coarse-clock-verified-steps/extract.py --raw results/<fresh-run>
```

C++ transforms LLVM and controls libbpf; Python orchestrates guests and
extracts reports. The runner reads the existing prepared module, libbpf
archive and KVM image, copying none of those canonical inputs. All prototype
code stays here; no whole-image batch runs.

## Compiler shape for U

The [exact shared cut, state and resumption description](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
