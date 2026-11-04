# Pass private sum as the fifth step argument

**Question:** With caller-read index and cursor-only returns, does passing
private sum as argument five change admission or stack use? This follows
[caller index](../bpf-private-continuation-caller-index/README.md).

**Setup:** Eight C entries pair step-read and caller-read sum at step sizes
1/4/16/40. Both pass private state, captured `end=records & 255`, the previous
returned cursor and caller-read index. Both initialize the same 24-byte private
continuation, return unsigned cursor and stop at end, with direct static call
ceilings 255/64/16/7. Both perform one volatile index read followed by one
volatile sum read per call, including the first and zero-count call. The new
form moves sum into the caller and passes it as an eight-byte fifth argument;
the step retains all state/result stores and final publication remains. Each
visit uses a static record-pointer dispatcher and eight global recurrences.
No packed result, extra range guard or independently verified step contract.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock counters](admission.csv):

| Step / sum read | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / step | admit | 123,852 | 2,766 | 246 | 56 |
| 1 / caller | admit | 123,852 | 2,766 | 246 | 57 |
| 4 / step | admit | 62,418 | 3,202 | 264 | 28 |
| 4 / caller | admit | 62,540 | 3,202 | 264 | 28 |
| 16 / step | admit | 112,769 | 4,675 | 374 | 35 |
| 16 / caller | admit | 112,798 | 4,675 | 374 | 35 |
| 40 / step | work limit | 1,000,001 | 32,390 | 494 | 52 |
| 40 / caller | work limit | 1,000,001 | 32,390 | 494 | 52 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Step-read controls
reproduce the preceding caller-index counters. Caller sum adds 0/122/29
processed instructions at sizes 1/4/16, with unchanged total and peak states.
One-visit maximum states per instruction rises by one. No eventual-work delta
is assigned to the failed pair in [paired counters](paired-counters.csv).
[Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv): step-read forty
stops after a record return, command read and sum/index update; caller-read
forty stops immediately after a record return to the step. Both exhaust work
before independent global recurrence validation, with no memory rejection.
Successful level-one logs retain aggregates and the last safe function, not paths.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 24,576 BPF
final comparisons match the single-visit oracle. Every form covers counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7 and
forward/backward/alternating/random commands. Checks cover result, observed
value, all continuation fields and unchanged inputs, commands and count.
Public state starts with unrelated values and result with `0x98765432`.
Admitted forms complete the full count in one invocation; rejected BPF forms
never execute. No timings or read/write history are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): caller-read
entries grow 35→36 slots; steps shrink 37→36 at one visit and remain 56 at
larger sizes, including forty. Entry/step instruction bytes change in every
pair; 28-slot record dispatcher bytes remain identical. Larger steps replace
the initial sum load with a register move and reorder the initial cursor move.
[Loaded code](functions.csv): one-visit pairs both use 692 slots and 4,049 JIT
bytes; four- and sixteen-visit pairs use 711/712 slots and 4,116/4,119 JIT bytes.
Entry JIT sizes grow 179→183 bytes; steps shrink 190→186 at one visit or
257→256 at larger admitted sizes. Each admitted program has 11 functions.
[Frames](stack.csv) remain entry 24 bytes, step 8 at one visit or 24 at larger
sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain four versus five
physical arguments, static step linkage and four-byte results. End/cursor/index
are four-byte scalars and the fifth sum is eight bytes; no argument is
specialized away. [Native sizes](native-code.csv): caller-read entries grow
155→159 bytes; steps shrink 126→117 at one visit and remain 175 at larger sizes.

**What it teaches:** Moving the remaining private read into a fifth scalar
argument preserves the measured small-step admissions without reducing stack
frames or verifier work. Total and peak state counts can stay equal while
processed work changes. Five-argument static steps still share the caller's
work budget. Changed registers and value flow identify no isolated call/read
cost or universal verifier mechanism. Final snapshots do not establish Linux
read/write history, faults, concurrency, lock/IRQ/RCU safety, independent pointer
authority, a compiler rule or WK gain. Next question: with five arguments fixed,
does swapping state and sum argument positions change work or stack use?

**Raw:** `results/proto-bpf-private-continuation-caller-sum-20261010/`. This
analysis and 13 adjacent CSVs (17,137 bytes total) cover the successful KVM run
and host build/code diagnostics. Full stock logs, KVM output, nine source
snapshots, BPF/native/JIT code and byte-exact archived scratch remain compressed.
Only archived duplicate scratch retires after the analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-sum/run.py --out results/proto-bpf-private-continuation-caller-sum-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-sum/extract.py --out results/proto-bpf-private-continuation-caller-sum-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-caller-sum
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-sum/compare-code.py --out results/proto-bpf-private-continuation-caller-sum-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-caller-sum
```
