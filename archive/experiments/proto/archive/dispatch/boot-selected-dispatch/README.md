# Closed dispatch with a selector fixed during execution

**Question.** For a target chosen during initialization, how do switches over
every set size from two to eight compare with direct BPF calls?

**Setup.** One XOR instruction per noinline target; identical argument and
result types. Every valid selector stays fixed through 31 samples of 4,096
calls. Direct and switch entries call the same target bodies. Separate native
and stock-JIT KVM guests check the outputs. CPU 0 is pinned; hardware CPU
cycles include user/kernel execution. No APIC device is touched.

**Result.** All fifteen programs admit with unchanged verifier limits.
All 1,085 timed direct/switch pairs match the 35 separate native cases; all eight
targets have distinguishable results. Direct entries occupy 19 BPF slots /
121 JIT bytes and need 28,684 processed verifier instructions.

| Targets | BPF slots / JIT bytes | Verifier work | Added cycles/call: range of selector medians |
|---:|---:|---:|---:|
| 2 | 32 / 222 | 32,793 | 6.31–7.09 |
| 3 | 38 / 267 | 32,802 | 6.97–8.95 |
| 4 | 47 / 321 | 32,813 | 7.05–9.07 |
| 5 | 53 / 366 | 32,820 | 6.07–9.26 |
| 6 | 59 / 411 | 32,829 | 5.96–9.01 |
| 7 | 65 / 456 | 32,837 | 6.03–9.97 |
| 8 | 71 / 501 | 32,845 | 7.84–9.97 |

**What it teaches.** Small closed dispatch sets admit cheaply, but even a
stable selection retains a branch tree, argument setup and an extra BPF
call/return in this form. Binding an immutable selection directly can avoid
that work. These are one-guest fixture costs, not APIC timings or a universal
call price. The earlier [uniform-selector experiment](../closed-dispatch/README.md)
did not measure this fixed-selector workload or sizes three through seven.

[Analysis](analysis.md), [summary](summary.csv), [per-selector timing](measurements.csv),
[all samples](samples.csv), [admissions](admission.csv), [native](native.csv).
Raw: `results/proto-boot-selected-dispatch-20261011-02/`, compressed. The first
run `-01/` is retained: its result sum did not distinguish selected targets.

```sh
python3 experiments/proto/archive/dispatch/boot-selected-dispatch/run.py --out results/<fresh-run>
python3 experiments/proto/archive/dispatch/boot-selected-dispatch/extract.py --raw results/<fresh-run>
```

The requested per-CPU counter arithmetic already has separate-native execution
evidence from U. [The analysis](analysis.md) and [rechecked extract](percpu-reused.csv)
retain that answer without another KVM run. `review-percpu.py` only reads it.
