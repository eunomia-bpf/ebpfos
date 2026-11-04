# Private record-loop state through direct BPF calls

**Question:** Can continuation state initialized on the BPF stack keep useful
cursor bounds across direct function returns, without public saved-state checks?
This follows [map-state re-entry](../bpf-record-loop-continuation/README.md).

**Setup:** Six C entries initialize a private 24-byte continuation to
`{sum=0, cursor=0, index=0, end=records & 255}`. A static function advances at most
1/4/16/40 records using `cursor < end`, then writes sum, cursor and index back to
the caller's stack. No `cursor <= end <= 255` entry check is added. The caller
makes a fixed number of direct calls, including empty calls after completion,
and publishes the final fields. One- and two-call controls use one-visit steps;
full forms make 255/64/16/7 calls respectively, covering any count 0–255.
Each record uses the existing static pointer dispatcher and eight global
recurrences. Volatile source-order arithmetic writes remain. The previous
public map continuation is initialized with unrelated values and is only
written by the entry; it supplies no bounds to the private state.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries use the same source and flags. C++ libbpf
harness, one one-vCPU/4-GiB KVM guest, canonical Linux 7.1.8 #10 SMP PREEMPT.
The stock verifier/JIT/budgets are unchanged. WK transports one fixture; no
whole-image batch, canonical IR/BTF/image copy or kernel/product edit.

**Result:** [Stock load counters](admission.csv):

| Visits per call / calls | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| 1 / 1 | admit | 4,006 | 80 | 80 | 4 |
| 1 / 2 | admit | 4,173 | 97 | 97 | 4 |
| 1 / 255 | admit | 106,431 | 3,032 | 268 | 58 |
| 4 / 64 | admit | 189,535 | 7,058 | 401 | 55 |
| 16 / 16 | work limit | 1,000,001 | 22,471 | 620 | 134 |
| 40 / 7 | work limit | 1,000,001 | 21,645 | 587 | 89 |

All limits are 1,000,000 and `mark_read=0`. Rejections return -7/errno 7;
success returns zero with incidental saved errno 22. Complete failing logs
are 60,821 bytes/809 lines and 253,198 bytes/2,831 lines. They stop while
exploring the caller's nested calls: the 16-visit form after a dispatcher return
from an assumed-valid global recurrence, the 40-visit form inside the step's
loop. Neither contains a memory-access rejection or starts independent global
function validation. These are censored work counts, not estimates of the work
needed to finish. [Failure excerpts](failure-trace.csv), [log scope](log-scope.csv).
Successful level-one logs retain aggregate counters, not detailed paths.

[Execution](execution.csv) and [checks](checks.csv): all 24,576 native and 16,384
BPF final comparisons match the single-visit oracle. Each form tests counts
0–255, recurrence counts 0/112, target distributions dominated by 0/7, and
forward/backward/alternating/random walks. One- and two-call controls compare
only `min(count, 1/2)` visits; full forms compare the entire count. Comparisons
cover result, observed value, all continuation fields and unchanged inputs,
commands and count. Only admitted BPF forms execute. There are no intermediate
boundary checks or timings.

[Loaded code](functions.csv): once/twice/full-one/full-four use respectively
679/690/690/709 instruction slots and 4,002/4,046/4,046/4,111 JIT bytes. Each has
11 functions. Full entries have 34 slots/173 JIT bytes; the one-visit step has
36/193 and the four-visit step 55/258; dispatchers have 28/136 and each recurrence
74/443. [Object code](object-code.csv) shows identical structure for full
4/16/40: only the step bound at `.text` slot 22 and caller bound at entry slot 10
change. Twice-one versus full-one differs only at entry slot 10.
[Exact differences](code-differences.csv), [native sizes](native-code.csv).
[Stack frames](stack.csv) are 24 bytes in entries, 8 in one-visit steps and 24
in larger steps; dispatchers and recurrences have zero local frame bytes.
These are individual frames, not total active stack use. [Physical
signatures](signatures.csv) retain one pointer argument in steps and dispatchers;
[BTF](btf-functions.csv) describes static linkage and the 24-byte continuation.
Unlike the constant map-address prototype, no step argument is specialized away.

**What it teaches:** Initialized private stack state and contextual static calls
are sufficient for address bounds in the admitted full one/four-visit forms.
A direct function boundary does not grant an independent verification budget:
nested exploration still rejects full sixteen/forty-visit forms. This changes
storage and invocation boundaries from public map re-entry, so it is not an
isolated splitting-cost comparison. It establishes no universal step-size
threshold, BPF cycle cost, Linux continuation lowering, intermediate-effects,
fault/concurrency or lock/IRQ/RCU proof, source-function admission credit or WK
gain. Next question: does stopping the outer loop when the private cursor reaches
end reduce work compared with its fixed number of calls?

**Raw:** `results/proto-bpf-private-record-continuation-20261010/`. This analysis
and 12 adjacent CSVs (13,977 bytes total) cover one successful KVM run and its
host build/code diagnostics. Complete stock logs, KVM output, source snapshots,
BPF/native/JIT code and byte-exact archived scratch remain compressed. Harness
stdout is unbuffered so load warnings do not split check records. Only archived
scratch retires after this analysis and extracts are pushed; raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-private-record-continuation/run.py --out results/proto-bpf-private-record-continuation-NEW
python3 experiments/proto/archive/loops/bpf-private-record-continuation/extract.py --out results/proto-bpf-private-record-continuation-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-record-continuation
python3 experiments/proto/archive/loops/bpf-private-record-continuation/compare-code.py --out results/proto-bpf-private-record-continuation-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-private-record-continuation
```
