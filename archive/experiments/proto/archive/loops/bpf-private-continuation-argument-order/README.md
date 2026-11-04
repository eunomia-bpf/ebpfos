# Swap private state and sum argument positions

**Question:** With five arguments fixed, does swapping state and sum positions
change verifier work or stack use? This follows
[caller sum](../bpf-private-continuation-caller-sum/README.md).

**Setup:** Eight C entries pair pointer-first and pointer-last static steps at
sizes 1/4/16/40. Pointer-first takes `(state,end,cursor,index,sum)`;
pointer-last takes `(sum,end,cursor,index,state)`. Both read private volatile
index followed by sum in the caller once per call, including zero count.
Both initialize the same 24-byte continuation, capture `end=records & 255`,
pass the previous returned cursor and stop when it reaches end. Direct call
ceilings remain 255/64/16/7. Step state/result stores and final publication
remain. Each visit uses the same static record-pointer dispatcher and eight
global recurrences. No result packing, extra guard or independent step contract.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** Every [stock counter](admission.csv) is equal within each pair:

| Step | Both verdicts | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 | admit | 123,852 | 2,766 | 246 | 57 |
| 4 | admit | 62,540 | 3,202 | 264 | 28 |
| 16 | admit | 112,798 | 4,675 | 374 | 35 |
| 40 | work limit | 1,000,001 | 32,390 | 494 | 52 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Pointer-first controls
reproduce the preceding five-argument counters. [Paired counters](paired-counters.csv)
record zero completed-work deltas and leave the failed pair's eventual delta
blank. [Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv): both
forty-visit forms stop immediately after a record return to the step, before
independent global recurrence validation, with no memory rejection. Their final
logged frame values match. This does not establish equality of all explored
paths; successful level-one logs retain aggregates and the last safe function.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 24,576 BPF
final comparisons match the single-visit oracle. Every form covers counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7 and
forward/backward/alternating/random commands. Checks cover result, observed
value, all continuation fields and unchanged inputs, commands and count.
Public state starts with unrelated values and result with `0x98765432`.
Admitted forms complete the full count in one invocation; rejected BPF forms
never execute. No timings or read/write history are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): both entries
use 36 slots, steps 36 at one visit or 56 at larger sizes, including forty.
Entry/step bytes change within every pair; 28-slot record dispatcher bytes
remain identical. The pointer moves from argument register R1 to R5 and sum
from R5 to R1, changing initial moves and final store
registers; larger steps also change the pointer spill source. [Loaded code](functions.csv): one-visit pairs both use 692 slots and
4,049 JIT bytes; four- and sixteen-visit pairs both use 712 slots with
4,119/4,120 JIT bytes. Entry JIT size stays 183 bytes, one-visit step 186;
larger admitted steps grow 256→257. Each admitted program has 11 functions.
[Frames](stack.csv) remain entry 24 bytes, step 8 at one visit or 24 at larger
sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain five physical
arguments, static step linkage and four-byte results. The eight-byte private
pointer occupies parameter index 0/4 and still points to volatile 24-byte
`Continuation`; sum is eight bytes and end/cursor/index four bytes.
No argument is specialized away. [Native sizes](native-code.csv): entries
stay 159 bytes, pointer-last steps grow 117→127 at one visit or 175→176 at
larger sizes.

**What it teaches:** This argument swap changes physical code without changing
measured admission, verifier counters or frame sizes. Parameter position alone
supplies no reason to expect cheaper private-state verification. Equal counters
do not prove equal verifier paths or execution cost. Final snapshots do not
establish Linux read/write history, faults, concurrency, lock/IRQ/RCU safety,
independent pointer authority, a compiler rule or WK gain. Next question: do the
six admitted forms with these two argument orders differ in cycles on the same
inputs, compared with their native builds in KVM?

**Raw:** `results/proto-bpf-private-continuation-argument-order-20261010/`. This
analysis and 13 adjacent CSVs (16,990 bytes total) cover the successful KVM run
and host build/code diagnostics. Full stock logs, KVM output, nine source
snapshots, BPF/native/JIT code and byte-exact archived scratch remain compressed.
Only archived duplicate scratch retires after the analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-order/run.py --out results/proto-bpf-private-continuation-argument-order-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-order/extract.py --out results/proto-bpf-private-continuation-argument-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-argument-order
python3 experiments/proto/archive/loops/bpf-private-continuation-argument-order/compare-code.py --out results/proto-bpf-private-continuation-argument-order-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-argument-order
```
