# Return the private continuation cursor

**Question:** Does returning a cursor instead of a completion flag change
verification work for larger private steps? This follows
[returned completion](../bpf-private-continuation-return-flag/README.md).

**Setup:** Eight C entries pair returned flags and cursors at step sizes
1/4/16/40. Both capture `end=records & 255`, initialize the same 24-byte private
stack continuation and keep outer ceilings of 255/64/16/7 direct static calls.
Flag steps return unsigned `cursor >= end`; cursor steps return unsigned cursor,
which the caller compares with its captured end. Both stop after completion,
retain one call for zero count and preserve the continuation/result stores.
Each visit uses the same static record-pointer dispatcher and eight global
recurrences. No public saved-state checks or product transformation are added.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place. Stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or kernel/product edit.

**Result:** [Stock counters](admission.csv):

| Step / return | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / flag | admit | 99,066 | 2,969 | 248 | 8 |
| 1 / cursor | admit | 72,287 | 3,303 | 270 | 52 |
| 4 / flag | admit | 90,157 | 3,249 | 298 | 55 |
| 4 / cursor | admit | 77,640 | 3,041 | 281 | 49 |
| 16 / flag | admit | 166,191 | 4,397 | 385 | 35 |
| 16 / cursor | work limit | 1,000,001 | 13,333 | 126 | 16 |
| 40 / flag | work limit | 1,000,001 | 33,990 | 434 | 87 |
| 40 / cursor | work limit | 1,000,001 | 13,451 | 167 | 38 |

All limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; rejections return -7/errno 7. Flag forms reproduce
the preceding counters. [Paired counters](paired-counters.csv): the cursor saves
26,779 processed instructions at step 1 and 12,517 at step 4, but loses step-16
admission. No eventual-work difference is assigned to budget-stopped comparisons.
The three failing logs stop in caller/step/dispatcher checking before independent
global recurrence validation. They report work limits and no memory rejection.
The cursor-40 excerpt reloads a broad 32-bit cursor, then the end comparison
narrows its range to 0–254; address bounds survive without completing verification.
[Failure excerpts](failure-trace.csv), [log scope](log-scope.csv). Successful logs
retain aggregates, not detailed successful paths or per-function work.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 20,480 BPF
final comparisons match the single-visit oracle. Each form checks counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7, and
forward/backward/alternating/random commands. Public continuation fields start
with unrelated values; result starts at `0x98765432`, including zero count.
Checks cover result, observed value, all continuation fields and unchanged
inputs, commands and count. Admitted forms complete the full count in one BPF
invocation. Rejected BPF forms never execute. No timings, intermediate observations
or step-call-count instrumentation are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): entries retain
31 BPF slots but change instructions. Cursor steps shrink from 42 to 37 slots
at size 1 and from 60 to 56 at larger sizes, including the rejected forms.
Record dispatcher bytes stay identical within pairs. [Loaded code](functions.csv):
flag-one/cursor-one use 693/688 slots and 4,052/4,041 JIT bytes;
flag-four/cursor-four use 711/707 and 4,115/4,113. Flag-sixteen uses 711/4,115.
Each admitted program has 11 functions. Entry JIT bytes grow from 159 to 166;
steps shrink from 213 to 195 or 276 to 267. [Native sizes](native-code.csv):
entries grow from 144 to 145 bytes; steps shrink from 146 to 128 or 199 to 195.
[Frames](stack.csv): entries use 24 bytes; one-visit steps shrink from 16 to 8;
larger steps stay at 24; dispatchers and recurrences use zero local bytes.
These are individual frames. [Physical signatures](signatures.csv)/[BTF](btf-functions.csv)
retain one pointer argument, static linkage and an LLVM `i32`/BTF four-byte
integer result in every step. No argument is specialized away.

**What it teaches:** A smaller cursor-return step can verify more cheaply at
small sizes while losing admission at sixteen visits. Equal physical argument
and result types do not make the two progress representations equivalent for
verification work. A lower peak-state counter does not imply admission. Moving
the completion comparison and retaining end in the caller changes generated
code and value flow; this is not an isolated comparison-opcode cost.
These fixtures establish no general threshold, BPF cycles, independent pointer
authority, Linux lowering or WK gain. Final snapshots do not prove read/write
history, faults, concurrency or lock/IRQ/RCU continuation safety. Next question:
does passing captured end as a scalar step argument instead of reloading it
from stack change the cursor form's result?

**Raw:** `results/proto-bpf-private-continuation-return-cursor-20261010/`. This
analysis and 13 adjacent CSVs (19,420 bytes total) cover one successful KVM run
and host build/code diagnostics. Complete stock logs, KVM output, source
snapshots, BPF/native/JIT code and byte-exact archived scratch remain compressed.
Harness stdout is unbuffered. Only archived scratch retires after this analysis
and extracts are pushed; raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-return-cursor/run.py --out results/proto-bpf-private-continuation-return-cursor-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-return-cursor/extract.py --out results/proto-bpf-private-continuation-return-cursor-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-return-cursor
python3 experiments/proto/archive/loops/bpf-private-continuation-return-cursor/compare-code.py --out results/proto-bpf-private-continuation-return-cursor-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-return-cursor
```
