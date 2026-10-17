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
python3 experiments/proto/archive/loops/coarse-clock-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/coarse-clock-verified-steps/extract.py --raw results/<fresh-run>
```

C++ transforms LLVM and controls libbpf; Python orchestrates guests and
extracts reports. The runner reads the existing prepared module, libbpf
archive and KVM image, copying none of those canonical inputs. All prototype
code stays here; no whole-image batch runs.

## Exact compiler shape for U

Cut the failed-validation edge `.loopexit` → source block `4`, after the
coarse seconds/nanoseconds stores, realtime-offset read and sequence reread.
Its resumption samples a new sequence and retries those source reads/writes.
Also cut `.preheader` → itself after an odd sequence read and the wait hint;
its resumption repeats the wait on that same sequence object. These are the
outer retry and inner wait respectively. Neither return reloads `mg_floor`:
that value is sampled once before source block `4` and must survive both cuts.
The later floor comparison and possible replacement timestamp writes remain
on the original completion path.

The unchanged record has 21 full-width cells/168 bytes: six reserved wrapper,
phase and result cells (phase 4/result 5), thirteen cells for demoted source
values and two appended cells for the output seconds/nanoseconds. Saved values
include the pre-loop floor, sequence samples/joins, realtime offset and exit
arithmetic. Stores to the two output cells take place on the source path
**before** the failed-validation pending return, and remain visible while
pending. Phase 0 starts, phases 1/2 resume their own headers, phase 3 is
complete; returns are pending 0, complete 1, invalid/NULL 2. The
[shared demotion rule](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
saves incoming PHI values before each cut. Sixteen finite calls group steps;
no source retry bound is introduced. Named blocks describe the canonical
source before the earlier prepared module's cloning and adapters.
