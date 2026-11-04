# Carry the returned cursor into the next private step

**Question:** Does passing the previous returned cursor into the next step,
rather than reloading it from private state, change the forty-visit result?
This follows [scalar end transport](../bpf-private-continuation-scalar-end/README.md).

**Setup:** Eight C entries pair reloaded and carried cursors at step sizes
1/4/16/40. Both pass captured `end=records & 255`, initialize the same 24-byte
private continuation, return unsigned cursor and stop when it reaches end.
Outer ceilings remain 255/64/16/7 direct static calls, including one call for
zero count. The carried form starts cursor at zero and passes each return as
the next cursor argument, removing the private volatile cursor read. Step
state/result stores and final publication remain. Each visit uses the same
static record-pointer dispatcher and eight global recurrences. No saved-state
guard is added.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, with stock verifier/JIT/budgets unchanged. WK transports only this
fixture; no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock counters](admission.csv):

| Step / cursor source | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / reload | admit | 72,421 | 3,306 | 270 | 52 |
| 1 / carry | admit | 68,460 | 2,842 | 290 | 53 |
| 4 / reload | admit | 76,219 | 3,014 | 283 | 50 |
| 4 / carry | admit | 62,246 | 3,203 | 264 | 31 |
| 16 / reload | admit | 160,559 | 4,456 | 406 | 31 |
| 16 / carry | admit | 112,768 | 4,675 | 374 | 35 |
| 40 / reload | work limit | 1,000,001 | 31,190 | 492 | 47 |
| 40 / carry | work limit | 1,000,001 | 32,390 | 494 | 54 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Reload controls reproduce
the preceding counters. Carrying cursor saves 3,961/13,973/47,791 processed
instructions at sizes 1/4/16 without changing admission. Total states increase
at four and sixteen despite less processed work. No eventual-work delta is
assigned to the failed pair in [paired counters](paired-counters.csv).
[Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv): reload-forty
stops in the record dispatch; carry-forty stops in the step after a record return,
command read and sum/index update. Both hit work limits before independent
global recurrence validation, with no memory rejection. Successful logs retain
aggregates and the last safe function, not detailed paths.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 24,576 BPF
final comparisons match the single-visit oracle. Every form covers counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7 and
forward/backward/alternating/random commands. Checks cover result, observed
value, all continuation fields and unchanged inputs, commands and count.
Public state starts with unrelated values and result with `0x98765432`.
Admitted forms complete the full count in one invocation; rejected BPF forms
never execute. No timings or intermediate observations are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): carried entries
grow 32→34 slots; steps grow 36→37 at one visit and 56→57 at larger sizes,
including the rejected form. Register allocation and zero-extension moves
change; record bytes remain identical within pairs. [Loaded code](functions.csv):
one-visit pairs use 688/691 slots and 4,039/4,047 JIT bytes; four- and
sixteen-visit pairs use 708/711 slots and 4,115/4,124 JIT bytes. Entry JIT sizes
are 168/176 bytes; step sizes are 191/191 at one visit and 267/268 at larger
admitted sizes. Each admitted program has 11 functions.
[Frames](stack.csv) remain entry 24 bytes, step 8 at one visit or 24 at larger
sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain two physical arguments
(pointer, four-byte end) versus three (plus four-byte cursor), static step
linkage and four-byte integer results; no argument is specialized away.
[Native sizes](native-code.csv): carried entries grow 149→151 bytes, one-visit
steps grow 127→128, and larger steps shrink 195→194.

**What it teaches:** Carrying progress across static calls can reduce verifier
work while enlarging compiled code, without improving the largest tested step's
admission. Changed registers and value flow prevent isolating one load cost or
verifier mechanism. Final snapshots do not justify removing a Linux volatile
read or establish read/write history, faults, concurrency, lock/IRQ/RCU safety,
independent pointer authority, a compiler rule or WK gain. No BPF cycle estimate
follows. Next question: does returning cursor and index together in a 64-bit
value and passing both into the next step change forty-visit admission?

**Raw:** `results/proto-bpf-private-continuation-carried-cursor-20261010/`. This
analysis and 13 adjacent CSVs (17,226 bytes total) cover the successful KVM run
and host build/code diagnostics. Full stock logs, KVM output, source snapshots,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Only
archived duplicate scratch retires after the analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/run.py --out results/proto-bpf-private-continuation-carried-cursor-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/extract.py --out results/proto-bpf-private-continuation-carried-cursor-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-carried-cursor
python3 experiments/proto/archive/loops/bpf-private-continuation-carried-cursor/compare-code.py --out results/proto-bpf-private-continuation-carried-cursor-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-carried-cursor
```
