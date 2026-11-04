# Stop private continuation calls at completion

**Question:** Does stopping a bounded outer loop when its private continuation
finishes reduce stock verification work? This follows
[fixed private continuation calls](../bpf-private-record-continuation/README.md).

**Setup:** Eight C entries pair fixed-call and stop-on-completion forms for
steps of 1/4/16/40 record visits. Both initialize a private 24-byte stack
continuation with cursor/index/sum zero and `end=records & 255`. The outer
countdown permits 255/64/16/7 calls respectively. The stop form adds
`if (state.cursor >= state.end) break` after the direct static call, retaining
one call for count zero. No public saved-state check is added. Each visit uses
the same static record-pointer dispatcher and eight global recurrences.
The step's volatile writes remain, including a result write on empty steps.
Stopping therefore omits repeated writes after completion; this comparison is
of final arithmetic state, not a proof that those effects may be removed from
Linux. No product transformation is implemented.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness, one one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place. Stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or kernel/product edit.

**Result:** [Stock counters](admission.csv):

| Step / outer form | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / fixed | admit | 106,431 | 3,032 | 268 | 58 |
| 1 / stop | admit | 65,222 | 3,163 | 290 | 51 |
| 4 / fixed | admit | 189,535 | 7,058 | 401 | 55 |
| 4 / stop | admit | 193,363 | 7,170 | 410 | 63 |
| 16 / fixed | work limit | 1,000,001 | 22,471 | 620 | 134 |
| 16 / stop | work limit | 1,000,001 | 22,689 | 589 | 123 |
| 40 / fixed | work limit | 1,000,001 | 21,645 | 587 | 89 |
| 40 / stop | work limit | 1,000,001 | 22,154 | 620 | 94 |

All limits are 1,000,000 and `mark_read=0`. Successful loads return zero
(incidental saved errno 22); rejections return -7/errno 7. The four fixed
forms reproduce the preceding prototype's counters. [Paired changes](paired-counters.csv):
stopping saves 41,209 processed instructions at step 1 but adds 3,828 at step 4;
total/peak states increase in both admitted pairs. Failed pairs stop
at the same budget, so no eventual-work difference is inferred.

The four complete failing logs end during contextual caller/step/dispatcher
exploration, before independent global recurrence validation. They contain
work-limit messages and no memory-access rejection. [Failure excerpts](failure-trace.csv)
and [log scope](log-scope.csv) retain exact lines and log sizes. Successful
level-one logs retain aggregates rather than detailed paths or per-function work.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 16,384 BPF
final comparisons match the single-visit oracle. Each form checks every count
0–255, recurrence counts 0/112, target distributions dominated by 0/7 and
forward/backward/alternating/random commands. Public continuation fields start
with unrelated values; result starts at `0x98765432`, including count zero.
Comparisons cover result, observed value, all continuation fields and unchanged
inputs, commands and count. All admitted forms complete the entire count in
one BPF invocation. Rejected BPF forms never execute. No timings, intermediate
boundary observations or step-call-count instrumentation are collected.

[Emitted code](object-code.csv)/[paired code comparison](code-comparison.csv):
the step and dispatcher instructions and relocations are byte-identical within
every pair. Fixed entries have 34 slots, stop entries 33, including for failed
loads. [Loaded code](functions.csv): step-1 fixed/stop use 690/689 slots and
4,046/4,038 JIT bytes; step-4 fixed/stop use 709/708 and 4,111/4,103. Each has
11 functions. Entries use 173/165 JIT bytes, steps 193/258, dispatchers 136,
and each recurrence 443. [Native entry sizes](native-code.csv) grow from 131 to
150 bytes. [Frames](stack.csv) stay at 24 bytes per entry and 8/24 per step;
dispatchers and recurrences use zero local bytes. These are individual frames.
[Physical signatures](signatures.csv) and [BTF](btf-functions.csv) retain one
pointer argument in every static step and dispatcher; no argument is specialized away.

**What it teaches:** Removing completed calls does not uniformly reduce verifier
work. This smaller stop entry lowers processed work for one-visit steps, raises
it for four-visit steps, and admits no tested larger step. Runtime iteration
count, static code size and verifier exploration are different quantities.
These bounded fixtures establish no general threshold, BPF cycle cost, faithful
Linux continuation rule, intermediate-effect/fault/concurrency or lock/IRQ/RCU
proof, independent pointer-authority contract or WK gain. Next question: can a
completion flag returned by the step replace the caller's continuation reloads
and change verification work?

**Raw:** `results/proto-bpf-private-continuation-early-stop-20261010/`. This analysis
and 13 adjacent CSVs (21,002 bytes total) cover one successful KVM run and host
build/code diagnostics. Complete stock logs, KVM output, source snapshots,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Harness
stdout is unbuffered. Only archived scratch retires after this analysis and
extracts are pushed; raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-early-stop/run.py --out results/proto-bpf-private-continuation-early-stop-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-early-stop/extract.py --out results/proto-bpf-private-continuation-early-stop-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-early-stop
python3 experiments/proto/archive/loops/bpf-private-continuation-early-stop/compare-code.py --out results/proto-bpf-private-continuation-early-stop-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-early-stop
```
