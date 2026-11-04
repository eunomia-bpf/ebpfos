# Stock verification of saved record-loop state

**Question:** Can a small BPF step reload and retain the record loop's variable
continuation state, and how much verification work does it require? This follows
[the native direct-call measurement](../native-record-loop-reentry/README.md).

**Setup:** Five C entries: unchecked one-visit stepping and checked steps of
1/4/16/40 visits. Each reloads sum, cursor, index and end count from a 24-byte
continuation in the data map. Checked forms capture each field once, return
without effects when `cursor > end || end > 255`, then use a fixed countdown
with `cursor < end`. Each visit uses the same static record-pointer dispatcher
and eight global recurrences. Source-order volatile writes remain. Unlike the
preceding grouped loop, this performs one visit per countdown iteration.
The checks define this fixture's public saved-state domain; they are not a
compiler rule, source-derived Linux precondition or WK repair.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries retain those flags. C++ libbpf harness.
One one-vCPU, 4-GiB KVM guest boots canonical Linux 7.1.8 #10 SMP PREEMPT in
place. Stock verifier/JIT/budgets unchanged. WK transport carries one fixture;
no whole-image batch, canonical IR/BTF/image copy or kernel/product edit.

**Result:** [Stock verdicts](admission.csv):

| Step | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| unchecked 1 | unbounded memory access | 31 | 2 | 2 | 0 |
| checked 1 | admit | 3,987 | 81 | 81 | 4 |
| checked 4 | admit | 4,660 | 109 | 109 | 4 |
| checked 16 | admit | 10,012 | 211 | 163 | 10 |
| checked 40 | admit | 17,961 | 489 | 186 | 23 |

All limits are 1,000,000 and `mark_read=0`. Unchecked returns -13/errno 13;
successful loads return zero with incidental saved errno 22. Its complete
5,288-byte/63-line log stops at program slot 24 inside the step, loading a command byte with cursor
range up to `0xfffffffe`: `R1 unbounded memory access`. This is a memory rejection,
not work exhaustion. [Failure excerpts](failure-trace.csv), [log scope](log-scope.csv).
Successful logs retain aggregates, not detailed successful paths or per-function
work. No general step-size admission threshold is established.

[Execution](execution.csv)/[checks](checks.csv) retain 16,384 BPF and 20,480 native
final checks, plus 720,464 BPF and 1,246,816 native boundary checks, all matching
the single-visit oracle. Every form checks counts 0–255 across recurrence counts
0/112, target distributions dominated by 0/7 and forward/backward/alternating/random
commands. Boundaries compare sum, cursor, index, end and observed value, and
unchanged inputs/count/commands. Zero-count and extra completed-state entries
are no-ops. [Twenty malformed-state cases](negatives.csv) return without changing
any data in accepted checked forms. Unchecked BPF never executes.

[Loaded functions](functions.csv): each admitted program has 11 functions.
Checked 1 uses 662 slots/3,942 JIT bytes; checked 4/16/40 each use 680/4,013.
Entries use five slots/39 JIT bytes, dispatchers 28/136, and each recurrence
74/443. Step sizes are 37/223 for one visit and 55/294 for larger quanta.
[Frames](stack.csv) are zero except 16 bytes in larger steps. [BTF](btf-functions.csv)
retains one continuation-pointer parameter and a void result for each static
step, but [optimized signatures](signatures.csv) show zero physical arguments:
LLVM specialized the constant map address. The fields remain runtime loads.
Record dispatchers retain a physical pointer argument. This measures scalar
continuation in known map storage, not an independent typed-pointer contract.

**What it teaches:** A finite quantum alone does not bound a reloaded command
cursor. This explicit saved-state domain admits all tested steps and supports
complete 255-visit arithmetic runs through re-entry. Loop organization and
entry contracts differ from the earlier whole-loop object that failed at 44;
this is not a controlled splitting-cost comparison. Re-entry uses userspace
`getpid` only for untimed checks. No BPF cycles, direct-runtime cost, intermediate
effects/fault/concurrency proof, lock/IRQ/RCU continuation rule or WK gain follows.
Next question: can privately owned continuation storage retain its cursor/end
invariant without checks at a public entry?

**Raw:** `results/proto-bpf-record-loop-continuation-20261010/`. This analysis and
12 adjacent CSVs (12,051 bytes total) cover one KVM run and host diagnostics.
[Reader attempts](host-reader.csv) returned 5/5/0: the original reader rejected
void return ID zero; the first repair still called concrete-type resolution
on zero. Handling the sentinel before resolution completed all 23 function rows.
No BPF fixture was rebuilt. Initial/corrected sources, diagnostics and the
original compiled build remain compressed. The completed guest's combined
stdout/stderr split two check records; extraction removes only recorded
[libbpf spans](stderr-spans.csv), joining existing stdout fragments without
inserting data. Strict workload counts agree with the guest completion record.
Original combined bytes, collector failure, recovered stdout, complete stock
logs, KVM output, native/BPF/JIT code and byte-exact archived scratch remain.
Only archived scratch retires after analysis/extracts are pushed; raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-record-loop-continuation/run.py --out results/proto-bpf-record-loop-continuation-NEW
python3 experiments/proto/archive/loops/bpf-record-loop-continuation/extract.py --out results/proto-bpf-record-loop-continuation-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-record-loop-continuation
```
