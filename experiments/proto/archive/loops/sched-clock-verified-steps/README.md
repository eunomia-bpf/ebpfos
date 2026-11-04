# Returning steps for the scheduler clock

**Question.** Can the generic loop cut admit the CPU part of
`native_sched_clock`, retaining its single counter sample across per-CPU
sequence retries and preserving the full multiply/shift conversion?

**Setup.** Extract one canonical Linux leaf. LLVM MC decodes its RDTSC and
five GS-relative loads; C++ lowers its unsigned 64-by-32 product and shifted
128-bit result into 64-bit arithmetic. Reuse the parser's backedge cut.
A native KVM guest runs the extracted original and observation clone with
real counter reads and a private GS-relative conversion record. A separate
stock-JIT guest uses the recorded counter and matching field-update histories.
The 1,652 cases cover both clock branches, two conversion banks, wraparound,
0–1,024 retries and source-defined shifts 0–127. No whole-image run.

**Result.** Unsplit rejects: `infinite loop detected at insn 18`. Both returning
forms admit and pass all 3,304 native-recorded comparisons, zero errors.
They preserve 612,748 source events and exactly one counter read per TSC
case. A 136-byte record retains its result sentinel through 62,592 pending
returns combined.

| Calls per entry | BPF slots | JIT bytes | Processed instructions | Pending returns |
|---:|---:|---:|---:|---:|
| 1 | 344 | 1,822 | 716 | 58,976 |
| 16 | 407 | 2,107 | 768 | 3,616 |

Step, providers and sixteen-call group verify independently; the processed
limit remains 1,000,000. Constructor cleanup, loader-section and diagnostic
reader failures are retained. Later repairs reuse the native result only
after checking that its leaf object and controller are byte-identical.

**What it teaches.** Resume at the sequence header, preserving the earlier
counter sample. Full sequence comparison matters: 144 histories change the
sequence while retaining its parity. A fresh original call differs in 596
cases because it samples a later counter; it is checked against its own
counter interval, not claimed equal to the earlier recorded call. The
arithmetic lowering preserves high product bits and the final 64-bit wrap.
This is finite fixture evidence. Live BPF counter operations, typed per-CPU
imports, CPU retention, writer ordering and compiled re-entry remain open.
Test fields include combinations outside Linux's usual producer settings.

See [analysis](analysis.md), [measurements](measurements.csv),
[comparisons](cases.csv), [native controls](native.csv),
[instructions](instructions.csv), [layout](layout.csv), [GS setup](gs.csv)
and [attempts](attempts.csv). Compressed raw:
`results/proto-sched-clock-verified-steps-20261012-01/` through `-04/`.

```sh
python3 experiments/proto/archive/loops/sched-clock-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/sched-clock-verified-steps/extract.py \
  --raw results/proto-sched-clock-verified-steps-20261012-04 \
  --attempt results/proto-sched-clock-verified-steps-20261012-01 \
  --attempt results/proto-sched-clock-verified-steps-20261012-02 \
  --attempt results/proto-sched-clock-verified-steps-20261012-03
```

## Compiler shape for U

The [exact shared cut, state and resumption description](../../../../../archive/experiments/proto/archive/loops/integer-parser-verified-steps/README.md#exact-compiler-shape-for-u) applies to this prototype's returning forms. Each taken source backedge stores its own header phase after predecessor values and source effects have been saved, then returns pending. Re-entry dispatches to that header; it does not restart the function or replay earlier source writes. The record size, source loops and measured effects above belong to this experiment; its private memory adapters do not establish live pointer or writer authority.
