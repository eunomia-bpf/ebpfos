# Pack private progress into bytes

**Question:** Does a 32-bit result with byte extraction restore the admissions
lost by [64-bit packed progress](../bpf-private-continuation-packed-progress/README.md)?

**Setup:** Eight C entries pair wide and byte packing at step sizes 1/4/16/40.
Both pass private continuation pointer, captured `end=records & 255`, cursor
and index; both retain state/result stores, early completion and outer direct
static call ceilings 255/64/16/7, including one call for zero count. Wide returns
`((unsigned long)index << 32) | cursor` and extracts 32-bit halves. Byte returns
`(index << 8) | cursor` as unsigned, then masks each extracted byte with 255.
Both values stay within 0–255 in this fixture, including final cursor 255;
this encoding is not for arbitrary two-word progress. The same 24-byte private
state, static record-pointer dispatcher and eight global recurrences remain.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, stock verifier/JIT/budgets unchanged. WK transports this fixture only;
no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** All eight [loads](admission.csv) return -7/errno 7 and stop at
1,000,001 processed instructions, limit 1,000,000, `mark_read=0`:

| Step / packing | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|
| 1 / wide | 26,937 | 576 | 42 |
| 1 / byte | 25,532 | 597 | 42 |
| 4 / wide | 28,662 | 589 | 42 |
| 4 / byte | 29,702 | 616 | 41 |
| 16 / wide | 31,492 | 524 | 47 |
| 16 / byte | 30,076 | 545 | 43 |
| 40 / wide | 30,661 | 535 | 45 |
| 40 / byte | 32,573 | 523 | 53 |

Wide controls reproduce the preceding counters. Byte packing restores no
admission. [Paired counters](paired-counters.csv) leave eventual-work deltas
blank because all comparisons stop at the budget. [Failure excerpts](failure-trace.csv)
and [log scope](log-scope.csv) show contextual step/dispatcher work limits before
independent global recurrence validation, with no memory rejection.
[Progress excerpts](progress-trace.csv) retain the first packing/unpacking path:
both forms pass exact cursor/index 1/255, 4/252, 16/240 or 40/216 into the next
step. These are selected verifier paths, not execution traces or a general
explanation of the failures.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native final
comparisons match the single-visit oracle over counts 0–255, recurrence counts
0/112, target distributions dominated by 0/7 and forward/backward/alternating/
random commands. Checks cover result, observed value, all continuation fields
and unchanged inputs, commands and count. Public state starts with unrelated
values and result with `0x98765432`. No BPF program admitted or executed;
[functions.csv](functions.csv) therefore has only its header. No JIT code,
timing or intermediate execution observations were collected.

[Object sizes](object-code.csv)/[comparison](code-comparison.csv): byte entries
grow 41→43 BPF slots while steps shrink 40→39 at one visit or 60→59 at larger
sizes. Record bytes remain identical within pairs. [Local frames](stack.csv)
remain entry 24 bytes, step 8/24, dispatcher/recurrences zero.
[LLVM signatures](signatures.csv)/[BTF](btf-functions.csv) retain all four
arguments and static linkage; result size changes from eight to four bytes.
[Native sizes](native-code.csv) shrink: entries 148→145 bytes, steps 118→116
or 176→174. These are generated sizes and individual frames, not runtime costs.

**What it teaches:** Narrower packing with explicit field masks can preserve
selected scalar values and shrink native code while still exhausting stock
verification work. Width, shifts, masks and caller value flow change together;
these measurements identify no single pruning mechanism or general packing
limit. Native final snapshots do not establish BPF equivalence, Linux volatile
read history, faults, concurrency, lock/IRQ/RCU continuation safety, independent
pointer authority, a compiler rule or WK gain. Next question: with cursor-only
returns restored, does loading index in the caller and passing it as the fourth
argument also lose admission?

**Raw:** `results/proto-bpf-private-continuation-byte-progress-20261010/`.
This analysis and 14 adjacent CSVs (54,450 bytes total) cover one completed KVM
run and host build/code/excerpt diagnostics. Full stock logs, KVM output,
source snapshots, BPF/native code and byte-exact archived scratch remain
compressed. Only archived duplicate scratch retires after the analysis and
extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-byte-progress/run.py --out results/proto-bpf-private-continuation-byte-progress-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-byte-progress/extract.py --out results/proto-bpf-private-continuation-byte-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-byte-progress
python3 experiments/proto/archive/loops/bpf-private-continuation-byte-progress/compare-code.py --out results/proto-bpf-private-continuation-byte-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-byte-progress
python3 experiments/proto/archive/loops/bpf-private-continuation-byte-progress/extract-progress.py --out results/proto-bpf-private-continuation-byte-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-byte-progress
```
