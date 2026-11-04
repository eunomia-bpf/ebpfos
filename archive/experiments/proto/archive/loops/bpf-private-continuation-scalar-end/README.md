# Pass the private step's end bound as a scalar

**Question:** Does passing the end captured by the caller, rather than loading
it from private continuation state, change verification of cursor-return steps?
This follows the [cursor-return prototype](../bpf-private-continuation-return-cursor/README.md).

**Setup:** Eight C entries pair stack-loaded and scalar-argument end bounds at
step sizes 1/4/16/40. Both capture `end=records & 255`, initialize the same
24-byte private continuation, return unsigned cursor and compare it with the
captured end in the caller. Outer ceilings remain 255/64/16/7 direct static
calls, with early completion and one call for zero count. The argument form
removes the private volatile `state->end` read; final end publication remains.
Each visit uses the same static record-pointer dispatcher and eight global
recurrences. No public saved-state guard is added.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, with unchanged stock verifier/JIT/budgets. WK transports only this
fixture; no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock counters](admission.csv):

| Step / end source | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / stack | admit | 72,287 | 3,303 | 270 | 52 |
| 1 / argument | admit | 72,421 | 3,306 | 270 | 52 |
| 4 / stack | admit | 77,640 | 3,041 | 281 | 49 |
| 4 / argument | admit | 76,219 | 3,014 | 283 | 50 |
| 16 / stack | work limit | 1,000,001 | 13,333 | 126 | 16 |
| 16 / argument | admit | 160,559 | 4,456 | 406 | 31 |
| 40 / stack | work limit | 1,000,001 | 13,451 | 167 | 38 |
| 40 / argument | work limit | 1,000,001 | 31,190 | 492 | 47 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Stack controls reproduce
the preceding counters. The argument adds 134 processed instructions at size 1,
saves 1,421 at size 4 and restores admission at size 16. Budget-stopped pairs
have no eventual-work delta in [paired counters](paired-counters.csv).
[Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv): all three
failures stop during contextual step/dispatcher checking before independent
global recurrence validation, with work-limit messages and no memory rejection.
Successful logs retain aggregates and the last safe function, not detailed paths.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 20,480 BPF
final comparisons match the single-visit oracle. Every form covers counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7 and
forward/backward/alternating/random commands. Checks cover result, observed
value, all continuation fields and unchanged inputs, commands and count.
Public state starts with unrelated values and result with `0x98765432`.
Admitted forms complete the full count in one invocation; rejected BPF forms
never execute. No timings or intermediate observations are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): argument entries
grow from 31 to 32 slots. Their one-visit steps shrink from 37 to 36; larger
steps retain 56 slots with changed registers/spills, including the rejected
forms. Record bytes are identical within pairs. [Loaded code](functions.csv):
one-visit pairs use 688/688 slots and 4,041/4,039 JIT bytes; four-visit pairs
use 707/708 and 4,113/4,115. Argument-sixteen uses 708 slots/4,115 JIT bytes.
Entry JIT sizes are 166/168 bytes; step sizes are 195/191 at one visit and
267/267 at four. Each admitted program has 11 functions.
[Frames](stack.csv) are unchanged: entry 24 bytes, step 8 at one visit or 24
at larger sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain the pointer in both
forms and an additional four-byte scalar in every argument step; no argument
is specialized away. Steps have static linkage and a four-byte integer result.
[Native sizes](native-code.csv): entries grow 145→149 bytes, one-visit steps
shrink 128→127, and larger steps remain 195.

**What it teaches:** Bound transport across a static call can change admission
without shrinking the larger step or its frame. Register allocation and spills
also change, so this does not isolate one stack-load cost or verifier mechanism.
The removal of a private volatile read is measured only against final snapshots;
this is no general Linux read-history, fault, concurrency or lock/IRQ/RCU proof.
No BPF cycle estimate, independent pointer authority, Linux lowering or WK gain
follows. Next question: does also carrying the returned cursor as a scalar into
the next step change the forty-visit result?

**Raw:** `results/proto-bpf-private-continuation-scalar-end-20261010/`. This
analysis and 13 adjacent CSVs (19,627 bytes total) cover the successful KVM run
and host build/code diagnostics. Full stock logs, KVM output, source snapshots,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Only
archived duplicate scratch retires after the report and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-scalar-end/run.py --out results/proto-bpf-private-continuation-scalar-end-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-scalar-end/extract.py --out results/proto-bpf-private-continuation-scalar-end-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-scalar-end
python3 experiments/proto/archive/loops/bpf-private-continuation-scalar-end/compare-code.py --out results/proto-bpf-private-continuation-scalar-end-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-scalar-end
```
