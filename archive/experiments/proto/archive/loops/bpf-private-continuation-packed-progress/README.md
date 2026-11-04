# Return cursor and index together from a private step

**Question:** Does returning cursor and index together and passing both into
the next step change forty-visit admission? This follows
[carried cursor](../bpf-private-continuation-carried-cursor/README.md).

**Setup:** Eight C entries pair cursor-only and packed progress at step sizes
1/4/16/40. Both pass captured `end=records & 255` and previous cursor, initialize
the same 24-byte private continuation and stop when returned cursor reaches end.
Outer ceilings remain 255/64/16/7 direct static calls, including one call for
zero count. Cursor-only steps reload private index. Packed steps also receive
index, initially zero, and return `((unsigned long)index << 32) | cursor`;
the caller extracts each half for the next call. The private volatile index
read is removed; step state/result stores and final publication remain. Each
visit uses the same static record-pointer dispatcher and eight global recurrences.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, with stock verifier/JIT/budgets unchanged. WK transports only this
fixture; no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock counters](admission.csv):

| Step / result | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / cursor | admit | 68,460 | 2,842 | 290 | 53 |
| 1 / packed | work limit | 1,000,001 | 26,937 | 576 | 42 |
| 4 / cursor | admit | 62,246 | 3,203 | 264 | 31 |
| 4 / packed | work limit | 1,000,001 | 28,662 | 589 | 42 |
| 16 / cursor | admit | 112,768 | 4,675 | 374 | 35 |
| 16 / packed | work limit | 1,000,001 | 31,492 | 524 | 47 |
| 40 / cursor | work limit | 1,000,001 | 32,390 | 494 | 54 |
| 40 / packed | work limit | 1,000,001 | 30,661 | 535 | 45 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Cursor controls reproduce
the preceding counters. All packed forms reject, losing three admissions.
[Paired counters](paired-counters.csv) assign no eventual-work delta to these
budget-stopped pairs. [Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv)
show work limits during contextual step/dispatcher checking before independent
global recurrence validation, with no memory rejection.

[Progress excerpts](progress-trace.csv) retain the first logged packing and
unpacking path for each packed form. The next call receives cursor/index
1/255, 4/252, 16/240 or 40/216 after the corresponding packed return. The
32-bit completion comparison uses the low half, and the high half becomes the
index argument. These particular verifier paths retain exact values; they
are not runtime traces or a general explanation of the work-limit failures.
Successful logs retain aggregates and the last safe function, not detailed paths.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 12,288
admitted-BPF final comparisons match the single-visit oracle. Every native
form covers counts 0–255, recurrence counts 0/112, target distributions
dominated by 0/7 and forward/backward/alternating/random commands. Checks
cover result, observed value, all continuation fields and unchanged inputs,
commands and count. Public state starts with unrelated values and result
with `0x98765432`. Admitted cursor forms complete the full count in one
invocation. Packed BPF forms never execute. No timings or intermediate
execution observations are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): packed entries
grow 34→41 slots; steps grow 37→40 at one visit and 57→60 at larger sizes.
Record bytes remain identical within pairs. [Loaded code](functions.csv) exists
only for cursor sizes 1/4/16: 691/711/711 slots and 4,047/4,124/4,124 JIT bytes,
with 11 functions each. No packed JIT code or execution cost is measured.
[Frames](stack.csv) remain entry 24 bytes, step 8 at one visit or 24 at larger
sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain three physical
arguments (pointer, end, cursor) versus four (plus index), static step linkage,
and four-byte cursor versus eight-byte packed integer results. No argument
is specialized away. [Native sizes](native-code.csv): packed entries shrink
151→148 bytes, one-visit steps 128→118 and larger steps 194→176.

**What it teaches:** Carrying another progress value in a packed return can
lose even one-visit admission while native code shrinks. Useful logged scalar
values do not imply verification completes. Additional argument transport,
packing, unpacking and register allocation all change; this isolates no single
verifier mechanism. Final snapshots do not justify removing a Linux volatile
read or establish read/write history, faults, concurrency, lock/IRQ/RCU safety,
independent pointer authority, a compiler rule or WK gain. Next question:
does packing the two 0–255 values into a 32-bit result with byte extraction
retain the lost admissions?

**Raw:** `results/proto-bpf-private-continuation-packed-progress-20261010/`.
This analysis and 14 adjacent CSVs (36,438 bytes total) cover the successful KVM
run and host build/code/excerpt diagnostics. Full stock logs, KVM output,
source snapshots, BPF/native and admitted JIT code, and byte-exact archived
scratch remain compressed. Only archived duplicate scratch retires after the
analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-packed-progress/run.py --out results/proto-bpf-private-continuation-packed-progress-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-packed-progress/extract.py --out results/proto-bpf-private-continuation-packed-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-packed-progress
python3 experiments/proto/archive/loops/bpf-private-continuation-packed-progress/compare-code.py --out results/proto-bpf-private-continuation-packed-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-packed-progress
python3 experiments/proto/archive/loops/bpf-private-continuation-packed-progress/extract-progress.py --out results/proto-bpf-private-continuation-packed-progress-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-packed-progress
```
