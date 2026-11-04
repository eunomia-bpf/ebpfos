# Closed indirect-call dispatch

Question: how much does a direct BPF dispatch over 2, 8 or 64 known targets cost
compared with direct calls and native indirect calls?

Setup: native Clang 18 `-O2` and BPF LLVM 18 `v3`, canonical stock `2d3e88d9f`
KVM, one CPU. Every noinline target performs one XOR with a distinct nonzero
constant. The selector cycles uniformly through the target set. BPF uses a
source `switch` to direct calls; native uses a function-pointer table. The
timing harness and 4,096-call batches are the published code-quality control.
Four fixtures run sequentially; all loads and native/BPF result comparisons
pass. Native disassembly confirms actual indirect tail jumps, not a devirtualized
call. Native direct dispatch tail-jumps too; BPF keeps an extra call/return pair.

| Path | Native cycles/call | BPF cycles/call | BPF instructions / JIT bytes |
|---|---:|---:|---:|
| Direct | 6.009 | 14.183 | 24 / 155 |
| 2 targets | 8.536 | 14.462 | 32 / 198 |
| 8 targets | 9.646 | 17.086 | 68 / 432 |
| 64 targets | 10.012 | 25.494 | 404 / 2,994 |

These are baseline-corrected medians of 31 samples of **hardware CPU cycles**,
with the limitations in the code-quality README: guest user/kernel accounting,
uncontrolled host frequency/scheduling, and BPF entry overhead amortized over
the batch. They include the common target body and benchmark loop. Relative to
the BPF direct control, dispatch adds 0.279, 2.903 and 11.311 cycles/call in this
uniform workload. These are not worst-case selector distributions. Counts
include the entry, dispatch and reachable targets.

Admission processed 40,974 / 40,983 / 41,025 / 41,417 instructions respectively;
maximum 4 states per instruction; total states 590 / 591 / 596 / 642. No stock
budget was raised. What it teaches: small closed sets are cheap here, but a
64-target decision tree grows code and costs roughly 80% more than the BPF
direct path. The direct-path gap also includes native tail-call optimization,
so attributing all of it to individual BPF instruction quality would be wrong.

Raw: `results/proto-closed-dispatch-uniform-20261010/`, compressed result table,
per-fixture KVM archives/serial, individual timing samples, native disassembly,
and build logs. The earlier `results/proto-closed-dispatch-20261010/` used
different arithmetic in different targets and is retained as an exploratory
run; only the uniform-body run is used above.

```sh
python3 experiments/proto/archive/dispatch/closed-dispatch/run.py \
  --out results/proto-closed-dispatch-repeat
```
