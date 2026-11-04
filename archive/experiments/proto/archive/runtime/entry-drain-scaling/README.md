# Cost of closing, inspecting and reopening many entries

**Question.** What does RT's existing compiled protocol cost with 8, 32 and
128 entry bindings belonging to one component?

**Setup.** Compile the unchanged runtime close/reopen and execution-record
inspection functions with LLVM 18.1.3, BPF v3. One stable inventory contains
one slot per entry. Separate native and eBPF KVM guests run the same serial
protocol with idle slots or held pending entries. Each of three loaded copies
has ten warmups and 101 measured trials per size and condition. Timers surround
the actual compiled phase inside the entry, excluding the test-run syscall.
No whole-image run, canonical copy, product edit or kernel change.

**Result.** All 13,635 protocol observations match the separate native run,
with zero errors. Three copies admit at 53,431 processed instructions; the
limit stays 1,000,000. Eight runtime functions verify independently. A late
entry refuses while closed; held entries produce `-EBUSY`, then complete
while closed and yield a successful new scan. A deliberate NULL caller is
rejected by the ordinary argument checks.

Median of the three loaded-copy medians, in nanoseconds:

| Entries / records | Close | Idle scan | Reopen | Close + idle scan + reopen | Total after held entries complete |
|---:|---:|---:|---:|---:|---:|
| 8 | 220 | 80 | 210 | 510 | 520 |
| 32 | 770 | 200 | 770 | 1,740 | 1,780 |
| 128 | 2,980 | 640 | 3,010 | 6,620 | 6,760 |

The total's loaded-copy median ranges are 510–510, 1,730–1,750 and
6,590–6,670 ns for the idle inventory. Empty timed phases cost about 30 ns;
subtracting each trial's three empty-phase intervals gives total medians of
420, 1,640 and 6,520 ns. All samples remain compressed; the CSVs retain both
observed timings and these adjustments.

**What it teaches.** This serial implementation performs one inventory-writer
transaction per binding for close and reopen. Both costs grow roughly with
entry count; record inspection is smaller in this fixture. Entry count and
record count are separate quantities in the runtime, although this experiment
sets them equal. These are management costs, excluding time spent waiting
for real callers, contention, code rebinding and code retirement.

Inlining every record check originally exhausted the verifier's unchanged
instruction budget. Ordinary outlining removes that repeated proof work,
provided pointer arguments carry checked `arg:nonnull` contracts. The C++
metadata tool adds BTF obligations at calls, without LLVM optimization
promises or changes to source effects. The native form uses the same outlined
runtime source. This is a private protocol measurement; the component has
many binding records, rather than 128 independently loaded source functions.

[Analysis](analysis.md), [summary](measurements.csv), [per-copy timings](timings.csv),
[admission](admission.csv), [attempts](attempts.csv).
Raw: `results/proto-entry-drain-scaling-20261012-01/` through `-07/`, compressed.
The final result is `-07/`; earlier build, limit, nullable-argument and log-capacity
failures remain separate. Image SHA256 `1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`:
L1 Linux 7.1.8 #2, built with Clang/LLD 18.1.3. It is the existing RT/U image,
not a claim of an unmodified upstream kernel.

```sh
python3 experiments/proto/archive/runtime/entry-drain-scaling/run.py --out results/<fresh-run>
python3 experiments/proto/archive/runtime/entry-drain-scaling/extract.py --raw results/<fresh-run>
```

`fixture.c` includes snapshots of the actual runtime C. `contracts.cpp` changes
LLVM debug metadata; `control.cpp` uses libbpf's C API. Python builds, launches
guests and extracts reports. The runner reads the existing image and library
in place and removes its expanded work directory after retaining compressed
sources, objects, logs and outputs.
