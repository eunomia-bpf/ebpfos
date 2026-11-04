# Static record-pointer dispatch at bounds 41–44

**Question:** Where does static record-pointer dispatch lose admission beyond
its [measured bound 40](../bpf-loop-record-pointer-argument/README.md)?

**Setup:** Four entries with guards 41, 42, 43 and 44. Each passes
`&data.inputs[index & 255]` to its own static, noinline dispatcher, which reads
count/seed/selector and calls one of eight shared global recurrence bodies.
Four-visit countdown groups precede the remainder. The captured 64-bit count,
command pointer and volatile effects follow the preceding fixture. Distinct
private names preserve each dispatch boundary through LLVM linking. Bound 43
permits ten full groups plus three visits; 44 permits eleven full groups.
This is a C fixture, not automatic Linux lowering or a WK repair.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries retain those flags. C++ libbpf harness.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place: Linux 7.1.8
#10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier, JIT and
budgets unchanged. WK transport carries only this fixture. No whole-image
batch, canonical IR/BTF/image copy or product/kernel edit.

**Result:** [Stock verdicts](admission.csv):

| Bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---|---:|---:|---:|---:|
| 41 | admit | 889,951 | 42,774 | 1,741 | 60 |
| 42 | admit | 889,951 | 42,774 | 1,741 | 60 |
| 43 | admit | 889,951 | 42,774 | 1,741 | 60 |
| 44 | work limit | 1,000,001 | 47,539 | 1,701 | 67 |

Limit 1,000,000 and `mark_read=0` throughout. Bound 44 returns -7/errno 7;
successful loads return zero with incidental saved errno 22. Completed work
at 41–43 leaves 110,049 instructions of budget and reproduces historical 40;
[adjacent bounds](adjacent.csv). Bound 44 adds 110,050 processed instructions
and 4,765 total states before stopping, while peak states fall by 40;
[deltas](proof-delta.csv). Its count is a capped failed prefix, not a completed
proof cost. This locates an observed adjacent 43/44 boundary for this fixture
and toolchain; it establishes no general monotonicity or kernel loop limit.

The complete failed log is 130,762 bytes/1,690 lines. It ends inside static
caller-context checking, after caller slot 47 enters the dispatcher with
record offset 480 (index 20), reads the three fields and takes selector 2.
Dispatcher slot 174 calls `inline_rec2`; the log assumes the global target
valid, then reports `BPF program is too large. Processed 1000001 insn`. No invalid-memory message
or independent static-dispatcher validation appears. [Selected failure](failure-trace.csv)
retains the first eight and last 24 lines; the full log stays compressed in
raw. [Log scope](log-scope.csv). The opening `UNKNOWN` prototype-size
message precedes normal `R1=ctx()` checking and is not the terminal failure.
Each successful log retains 179 bytes of aggregate statistics and the last
recurrence's safe message, without a detailed successful trace or
per-function work attribution.

All [2,064 BPF cases](checks.csv) and [2,784 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Each admitted entry
checks every count 0–bound (672/688/704 cases); native additionally checks all
720 bound-44 cases. Every count has 16 cases: recurrence counts 0/112,
two target distributions dominated by 0/7 and four command patterns. All
remainder classes execute. [Native controls](native-control.csv) reproduce
656 historical bound-40 cases per entry; the 16/32/48/64 newly allowed native
cases use the oracle. Final sum/observed and unchanged inputs/count/commands
are checked; no intermediate-write, fault, concurrency or Linux-equivalence
proof. Rejected bound-44 BPF and above-bound returns never execute. No cycles
or re-entry cost. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv), [commands](walks.csv).

[Code comparisons](linkage-code.csv) find only guard immediate bytes 76/84
change between entries, with equal relocation tuples. Every dispatcher has
identical unlinked bytes and relocations, including against historical 40;
[controls](control.csv). Entries retain 1,200 bytes/150 slots/139 instructions,
13 branches/seven calls, 40-byte frames and 7/5 stack loads/stores.
Dispatchers retain 224 bytes/28 instructions, seven branches/eight calls and
zero frames. [Detailed code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv).
[BTF](btf-functions.csv) gives each private dispatcher linkage 0, one 8-byte
pointer to const/volatile 24-byte `Input`, no nonnull tag and an 8-byte result.
[Optimized signatures](optimized-signature.csv) retain one physical pointer
argument in all four internal `fastcc` bodies; no argument-removal confound.
Each admitted entry loads ten functions, 770 slots and 4,388 total JIT bytes:
entry 708, dispatcher 136, eight recurrences 443 each. [Functions](functions.csv),
[entry JIT](jit-entries.csv). Native entry/dispatcher sizes are 454/91 bytes;
native dispatch tail-transfers while BPF calls and returns. [Native functions](native-functions.csv),
[IR](ir.csv), [frontend](frontend.csv), [entry comparisons](code.csv).
No relocated/JIT byte equality or runtime speed follows from these sizes.

**What it teaches:** An ordinary record-pointer interface retains admission
through every measured bound 40–43, then exhausts stock work when an eleventh
full group becomes possible. Fixed emitted size, small frames and falling peak
states do not predict admission. The [earlier scalar-index fixture](../bpf-loop-four-eleventh-group/README.md)
also admitted 43 and failed 44: this pointer interface does not advance those
measured endpoints. Neither result chooses a Linux lowering or credits WK.
Next question: what does bounded-step re-entry cost for an input-dependent
loop that cannot fit its complete verification into stock work?

**Data/raw:** `results/proto-bpf-loop-record-static-eleventh-group-20261010/`.
This analysis and adjacent CSVs (457,728 bytes total) cover one KVM run and
host code/BTF inspection. Historical raw is
`results/proto-bpf-loop-record-pointer-argument-20261010/`, covered by its
[report](../bpf-loop-record-pointer-argument/README.md) and CSVs.
Compressed sources/build output, complete stock logs, KVM output, public
BPF/JIT dumps and byte-exact archived scratch remain. Only archived scratch
retires after analysis/extracts are pushed; compressed raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/run.py --out results/proto-bpf-loop-record-static-eleventh-group-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/extract.py --out results/proto-bpf-loop-record-static-eleventh-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group
python3 experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group/inspect-linkage.py --out results/proto-bpf-loop-record-static-eleventh-group-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-eleventh-group
```
The last command reads retained bound-40 raw and current run scratch.
