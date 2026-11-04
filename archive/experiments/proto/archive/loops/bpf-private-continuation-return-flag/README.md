# Return completion from a private BPF step

**Question:** Can a completion flag returned by the step replace the caller's
cursor/end reloads and change stock verification work? This follows
[early completion through stack reloads](../bpf-private-continuation-early-stop/README.md).

**Setup:** Eight C entries pair stack-reload and returned-flag forms at steps
of 1/4/16/40 record visits. Both initialize a private 24-byte continuation to
`{sum=0, cursor=0, index=0, end=records & 255}`. Both stop after a completed call,
retain one call for count zero and keep outer ceilings of 255/64/16/7 calls.
The reload form calls a void static step and tests the volatile cursor/end.
The flag form returns unsigned `cursor >= end` using the values already captured
inside the step. The same continuation stores and volatile result writes remain.
Each visit uses the same static record-pointer dispatcher and eight global
recurrences. No public saved-state checks or product transformation are added.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness. One one-vCPU/4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT
in place. Stock verifier/JIT/budgets unchanged. WK transports only this fixture;
no whole-image batch, canonical IR/BTF/image copy or kernel/product edit.

**Result:** [Stock counters](admission.csv):

| Step / completion source | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / reload | admit | 65,222 | 3,163 | 290 | 51 |
| 1 / flag | admit | 99,066 | 2,969 | 248 | 8 |
| 4 / reload | admit | 193,363 | 7,170 | 410 | 63 |
| 4 / flag | admit | 90,157 | 3,249 | 298 | 55 |
| 16 / reload | work limit | 1,000,001 | 22,689 | 589 | 123 |
| 16 / flag | admit | 166,191 | 4,397 | 385 | 35 |
| 40 / reload | work limit | 1,000,001 | 22,154 | 620 | 94 |
| 40 / flag | work limit | 1,000,001 | 33,990 | 434 | 87 |

All limits are 1,000,000 and `mark_read=0`. Successful loads return zero with
incidental saved errno 22; rejections return -7/errno 7. Reload counters reproduce
the preceding stopped forms. [Paired counters](paired-counters.csv): returning
the flag adds 33,844 processed instructions at step 1, saves 103,206 at step 4
and admits step 16. No eventual-work difference is assigned to budget-stopped
comparisons. The three failing logs end during caller/step/dispatcher checking,
not independent global recurrence validation. They contain work-limit messages
and no memory-access rejection. [Exact failure excerpts](failure-trace.csv),
[log sizes and scope](log-scope.csv). Successful logs retain aggregate counters,
not detailed paths or per-function work.

[Execution](execution.csv)/[checks](checks.csv): all 32,768 native and 20,480 BPF
final comparisons match the single-visit oracle. Every form checks counts 0–255,
recurrence counts 0/112, target distributions dominated by 0/7, and
forward/backward/alternating/random walks. Public continuation fields start
with unrelated values; result starts at `0x98765432`, including count zero.
Checks compare result, observed value, all continuation fields and unchanged
inputs, commands and count. Admitted forms complete the full count in one BPF
invocation. Failed BPF forms never execute. No timings, intermediate observations
or step-call-count instrumentation are collected.

[Object code](object-code.csv)/[comparison](code-comparison.csv): returned flags
shrink entries from 33 to 31 BPF slots, but grow one-visit steps from 36 to 42
and larger steps from 55 to 60. Record dispatcher bytes stay identical within
pairs. This changes generated step code as well as removing caller reloads;
it does not isolate the cost of two loads. [Loaded code](functions.csv):
reload-one/flag-one use 689/693 slots and 4,038/4,052 JIT bytes;
reload-four/flag-four use 708/711 and 4,103/4,115. Flag-sixteen also uses 711/4,115.
Each program has 11 functions. Entry JIT bytes fall from 165 to 159; step bytes
grow from 193 to 213 at one visit and 258 to 276 at larger steps.
[Native sizes](native-code.csv): entries shrink from 150 to 144 bytes while
steps grow from 129 to 146 or 190 to 199. [Frames](stack.csv): all entries use
24 bytes; one-visit steps grow from 8 to 16, larger steps stay at 24; dispatchers
and recurrences use zero local bytes. These are individual frames.
[Optimized signatures](signatures.csv)/[BTF](btf-functions.csv): all steps retain
one physical pointer argument and static linkage. Flag steps return LLVM `i32`
and BTF four-byte integers; reload steps return void. No argument is specialized away.

**What it teaches:** Returning completion can materially change verification
work and admit this larger private step, despite growing the compiled program.
The one-visit regression and forty-visit rejection rule out a universal benefit
or general admission threshold. A smaller peak-state count does not imply
completion within the work budget. This is private scalar stack state checked
in caller context, not independent typed-pointer authority or a WK fix.
Final-state checks do not establish volatile-read history, faults, concurrency
or lock/IRQ/RCU continuation safety; no BPF cycle claim or Linux lowering follows.
Next question: does returning the cursor instead of a Boolean completion flag
change verification work for the larger steps?

**Raw:** `results/proto-bpf-private-continuation-return-flag-20261010/`. This analysis
and 13 adjacent CSVs (18,321 bytes total) cover one successful KVM run and host
build/code diagnostics. Complete stock logs, KVM output, source snapshots,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Harness
stdout is unbuffered. Only archived scratch retires after this analysis and
extracts are pushed; raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-private-continuation-return-flag/run.py --out results/proto-bpf-private-continuation-return-flag-NEW
python3 experiments/proto/archive/loops/bpf-private-continuation-return-flag/extract.py --out results/proto-bpf-private-continuation-return-flag-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-return-flag
python3 experiments/proto/archive/loops/bpf-private-continuation-return-flag/compare-code.py --out results/proto-bpf-private-continuation-return-flag-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-continuation-return-flag
```
