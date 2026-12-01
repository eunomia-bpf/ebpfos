# Static versus global record-pointer dispatch at bound 35

**Question:** How much verification work does static caller-context dispatch
cost at bound 35 compared with the admitted global nonnull pointer interface?
The [preceding prototype](../bpf-loop-record-nullable-callee/README.md) rejected
the ordinary global callee after finishing caller checking.

**Setup:** Two entries, `s35` (static, noinline) and `n35` (global, noinline,
stock `arg:nonnull`). Both pass `&data.inputs[index & 255]`, read the same
count/seed/selector and select the same eight global recurrences. Four-visit
countdown groups precede the remainder; captured 64-bit count, command pointer
and volatile effects stay unchanged. Static checking retains caller context;
global checking uses its independent nonnull contract. No runtime null guard,
bytecode rewrite or automatic Linux lowering.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries/dispatchers retain those flags. C++
libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and budgets unchanged. WK transport carries only this fixture. No
whole-image batch, canonical IR/BTF/image copy, or product/kernel edit.

**Result:** Both admit; [verdicts](admission.csv):

| Dispatcher | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|
| global nonnull | 576,971 | 21,024 | 275 | 24 |
| static | 497,877 | 25,925 | 1,494 | 52 |

All limits are 1,000,000, `mark_read=0`, load return zero with incidental saved
errno 22. The completed static/global comparison reduces processed work by
79,094, while adding 4,901 total states, 1,219 peak states and 28 maximum
states/instruction; [differences](proof-delta.csv). Remaining instruction
budget is 502,123 static versus 423,029 global. These are two completed
verifications. More explored/retained states do not imply more processed
instructions here. Success logs retain only 179/178 bytes of aggregate
statistics and the final recurrence's safe message; [log scope](log-scope.csv).
There is no detailed successful trace or per-function work attribution, so
this does not identify one pruning mechanism or establish a general ordering.
[Failure trace](failure-trace.csv) is header-only: this run has no rejection.

All [1,152 BPF cases](checks.csv) and [1,152 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Each form checks every
count 0–35 (576 cases), all four remainder classes, recurrence counts 0/112,
two distributions dominated by targets 0/7 and four command patterns. Every
count has 32 BPF/32 native checks. [Native controls](native-control.csv)
reproduce the bound-40 predecessor outputs and unchanged-input flags on the
same bounded domains. Final sum/observed and unchanged inputs/count/commands
are checked; no intermediate-write, fault, concurrency or Linux-equivalence
proof. No above-bound execution, cycles or bounded-step re-entry timing.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv).

[Unlinked bytes](linkage-code.csv) match: both entries have 1,200 bytes,
150 slots/139 instructions, 13 branches/seven calls, 40-byte frames and 7/5
stack loads/stores. Entry relocation tuples differ only by static `.text`
versus global dispatcher name. Both dispatcher bodies have identical
224 bytes/28 instructions and relocation tuples, seven branches/eight calls
and zero frames. [Code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv).
This compares matching generated code with different verification boundaries
and contracts; it is not solely a changed BTF-linkage bit.

[BTF](btf-functions.csv) gives static/global linkage 0/1, each with one 8-byte
pointer to const/volatile 24-byte `Input` and an 8-byte integer result. Only
the global has `arg:nonnull`. [Optimized signatures](optimized-signature.csv)
retain one physical pointer argument in both bodies: internal `fastcc` static
and external global. The earlier [constant one-visit specialization](../../native-abi/bpf-record-pointer-nonnull/README.md)
removed the static argument; that confound does not occur here.

Both load ten functions, 770 slots and 4,388 total JIT bytes: entry 708,
dispatcher 136, eight recurrences 443 each. The recurrences retain 74 slots
and zero frames. [Functions](functions.csv), [entry JIT](jit-entries.csv),
[native functions](native-functions.csv), [IR](ir.csv), [frontend](frontend.csv),
[entry comparisons](code.csv). Native entry/dispatcher sizes are 454/91 bytes;
native dispatchers tail-transfer while BPF calls and returns. Equal sizes
and unlinked text establish no relocated/JIT byte equality or cycle result.

The global entry reproduces its preceding bound-35 bytes and work. Static
bound 35 differs from prior static bound 40 only at guard immediate bytes
76/84, with equal relocation tuples; work falls from 889,951 to 497,877.
[Historical controls](control.csv). These are separate completed runs, not
a static per-iteration cost or general monotonicity proof.

**What it teaches:** Static context uses fewer processed instructions at this
bound while keeping many more states. Global verification is not guaranteed
to minimize every resource even when its contract admits the program. Measure
work and state counts separately, and inspect physical arguments before
comparing boundaries. No pointer-chain/field-authority model, source-level
Linux annotation rule, workstream-U decision or WK gain follows. Next question:
what does the static pointer form cost at the next full-group bound, 36?

**Data/raw:** `results/proto-bpf-loop-record-static-at-35-20261010/`.
This analysis and adjacent CSVs (363,662 bytes total) cover one KVM run and
host code/BTF diagnostics. Prior raw is
`results/proto-bpf-loop-record-nullable-callee-20261010/`,
`results/proto-bpf-loop-record-pointer-argument-20261010/` and
`results/proto-bpf-loop-record-nonnull-work-20261010/`, covered by their
[bound-35](../bpf-loop-record-nullable-callee/README.md),
[static bound-40](../bpf-loop-record-pointer-argument/README.md) and
[bound-40 native controls](../bpf-loop-record-nonnull-work/README.md) reports.
Compressed sources/build output, stock logs, KVM output, public BPF/JIT dumps
and byte-exact archived scratch remain. Only archived scratch retires after
analysis/extracts are pushed; compressed raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-35/run.py --out results/proto-bpf-loop-record-static-at-35-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-35/extract.py --out results/proto-bpf-loop-record-static-at-35-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-at-35
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-35/inspect-linkage.py --out results/proto-bpf-loop-record-static-at-35-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-at-35
```
The last command reads the three retained predecessor runs and new run scratch.
