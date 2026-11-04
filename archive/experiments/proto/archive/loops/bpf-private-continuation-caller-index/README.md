# Read private index in the caller and pass it into the step

**Question:** With cursor-only returns restored, does moving the private index
read into the caller and passing a fourth argument lose the small-step
admissions? This follows [byte progress](../bpf-private-continuation-byte-progress/README.md)
and uses the [carried-cursor](../bpf-private-continuation-carried-cursor/README.md)
form as its control.

**Setup:** Eight C entries pair step-read and caller-read index at step sizes
1/4/16/40. Both pass captured `end=records & 255` and the previous returned
cursor, initialize the same 24-byte private continuation, return unsigned cursor
and stop at end. Direct static call ceilings remain 255/64/16/7. Both read the
private volatile index once per call, including the first and zero-count call;
the caller-read form passes that value as argument four. The step still reads
sum. Index-before-sum read order, state/result stores and final publication
remain. Each visit uses a static record-pointer dispatcher and eight global
recurrences. No packed result, extra range guard or independent step contract.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place, stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock counters](admission.csv):

| Step / index read | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / step | admit | 68,460 | 2,842 | 290 | 53 |
| 1 / caller | admit | 123,852 | 2,766 | 246 | 56 |
| 4 / step | admit | 62,246 | 3,203 | 264 | 31 |
| 4 / caller | admit | 62,418 | 3,202 | 264 | 28 |
| 16 / step | admit | 112,768 | 4,675 | 374 | 35 |
| 16 / caller | admit | 112,769 | 4,675 | 374 | 35 |
| 40 / step | work limit | 1,000,001 | 32,390 | 494 | 54 |
| 40 / caller | work limit | 1,000,001 | 32,390 | 494 | 52 |

Limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; failures return -7/errno 7. Step-read controls
reproduce the preceding carried-cursor counters. Caller reads preserve admission
and add 55,392/172/1 processed instructions at sizes 1/4/16. One-visit total and
peak states fall despite more processed work. No eventual-work delta is assigned
to the failed pair in [paired counters](paired-counters.csv).
[Failure excerpts](failure-trace.csv)/[log scope](log-scope.csv): both forty-visit
forms stop inside the step after a record return, command read and sum/index
update, before independent global recurrence validation, with no memory rejection.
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
entries grow 34→35 slots; steps remain 37 at one visit and shrink 57→56 at
larger sizes, including forty. Instruction bytes change in every entry/step
pair; 28-slot record dispatcher bytes remain identical.
[Loaded code](functions.csv): one-visit pairs use 691/692 slots and 4,047/4,049
JIT bytes; four- and sixteen-visit pairs use 711/711 slots and 4,124/4,116 JIT
bytes. Entry JIT sizes grow 176→179 bytes; steps shrink 191→190 at one visit or
268→257 at larger admitted sizes. Each admitted program has 11 functions.
[Frames](stack.csv) remain entry 24 bytes, step 8 at one visit or 24 at larger
sizes, dispatcher/recurrences zero; these are individual frames.
[Signatures](signatures.csv)/[BTF](btf-functions.csv) retain three versus four
physical arguments (private pointer and four-byte scalars), static step linkage
and four-byte results; no argument is specialized away.
[Native sizes](native-code.csv): caller-read entries grow 151→155 bytes, steps
shrink 128→126 at one visit or 194→175 at larger sizes.

**What it teaches:** A fourth scalar argument and caller-side index read can
retain small-step admission with cursor-only results. Four arguments alone do
not explain the earlier packed-return failures. Moving a read across the call
still changes registers and value flow; this identifies no single verifier
mechanism or load/call cost. Fewer states and smaller steps do not guarantee less
verification work. Final snapshots do not establish Linux read/write history,
faults, concurrency, lock/IRQ/RCU safety, independent pointer authority, a
compiler rule or WK gain. Next question: with caller-read index and cursor-only
returns, does passing private sum as argument five change admission or spills?

**Raw:** `results/proto-bpf-private-continuation-caller-index-20261010/`. This
analysis and 13 adjacent CSVs (17,035 bytes total) cover the successful KVM run
and host build/code diagnostics. Full stock logs, KVM output, nine source
snapshots, BPF/native/JIT code and byte-exact archived scratch remain compressed.
Only archived duplicate scratch retires after the analysis and extracts are pushed.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-index/run.py --out results/proto-bpf-private-continuation-caller-index-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-index/extract.py --out results/proto-bpf-private-continuation-caller-index-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-caller-index
python3 experiments/proto/archive/loops/bpf-private-continuation-caller-index/compare-code.py --out results/proto-bpf-private-continuation-caller-index-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-caller-index
```
