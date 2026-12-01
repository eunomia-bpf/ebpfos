# Static record-pointer dispatch at the ninth full loop group

**Question:** Does static pointer dispatch admit at bound 36, where global
nonnull dispatch exhausted caller work, and how much more work does it need
than the [admitted bound-35 form](../bpf-loop-record-static-at-35/README.md)?

**Setup:** Two entries, `s36` (static, noinline) and `n36` (global, noinline,
stock `arg:nonnull`). Both pass `&data.inputs[index & 255]`, read the same
count/seed/selector and select the same eight global recurrences. Four-visit
countdown groups precede the remainder; captured 64-bit count, command pointer
and volatile effects stay unchanged. Bound 36 permits nine full groups.
Static checking retains caller context; global checking uses its independent
nonnull contract. No executable null guard, bytecode rewrite or automatic
Linux lowering. Only the bound changes against each preceding bound-35 entry.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries/dispatchers retain those flags. C++
libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and budgets unchanged. WK transport carries only this fixture. No
whole-image batch, canonical IR/BTF/image copy, or product/kernel edit.

**Result:** [Stock verdicts](admission.csv):

| Dispatcher | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| global nonnull | caller work limit | 1,000,001 | 35,014 | 226 | 30 |
| static | admit | 654,630 | 32,275 | 1,533 | 63 |

All limits are 1,000,000 and `mark_read=0`. Global returns -7/errno 7; static
returns zero with incidental saved errno 22. Static retains 345,370
instructions of budget. The static/global [difference](proof-delta.csv)
compares completed verification with a capped failed prefix, not two
completed proofs. No loaded/JIT output or execution for the rejected global.

The [adjacent-bound table](adjacent.csv) cites both runs. Static 35 to 36 rises
from 497,877 to 654,630 processed instructions (+156,753), total states from
25,925 to 32,275 (+6,350), peak from 1,494 to 1,533 (+39), maximum from 52 to
63 (+11). Global 35 admitted at 576,971; global 36 stops in the caller.
This is a measured adjacent bound change, not a per-iteration cost or general
monotonicity result. Static bound 40 also admitted in its [earlier report](../bpf-loop-record-pointer-argument/README.md);
no static failure threshold is located here.

The complete 64,532-byte global log ends at caller slot 124, `r1 += r2`,
after masking index 21 and scaling it to offset 504, then
`BPF program is too large. Processed 1000001 insn`. [Failure extract](failure-trace.csv)
retains all 832 lines. No independent `nonnull_record` validation starts and
no invalid-memory diagnostic appears; [log scope](log-scope.csv). The opening
`UNKNOWN` entry-prototype size diagnostic precedes ordinary `R1=ctx()`
checking and is not the final failure. This reproduces the verdict, aggregate
counters and terminal slot in the [earlier global-36 run](../bpf-loop-record-pointer-smaller-bounds/README.md);
no full relocated/log byte equality is claimed. The successful static log
retains 179 bytes of aggregate statistics and the last recurrence's safe
message; no detailed successful trace or per-function work attribution.

All [592 admitted BPF cases](checks.csv) and [1,184 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Static BPF and each
native form check every count 0–36 (592 cases), all four remainder classes,
recurrence counts 0/112, two distributions dominated by targets 0/7 and four
command patterns. Each count has 16 BPF/32 native checks. [Native controls](native-control.csv)
reproduce bound-40 predecessor outputs and unchanged-input flags on these
domains. Checks compare final sum/observed and unchanged inputs/count/commands;
no intermediate-write, fault, concurrency or Linux-equivalence proof.
No above-bound execution, cycles or bounded-step re-entry timing.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv).

[Unlinked bytes](linkage-code.csv) match between the two forms: entries
1,200 bytes, 150 slots/139 instructions, 13 branches/seven calls, 40-byte
frames, 7/5 stack loads/stores; entry relocation tuples differ only by static
`.text` versus global dispatcher name. Dispatchers retain identical
224 bytes/28 instructions and relocation tuples, seven branches/eight calls
and zero frames. Against bound 35, only guard immediate bytes 76/84 differ,
with equal relocation tuples; [controls](control.csv). [Detailed code](dispatch-code.csv),
[ELF](elf.csv), [stack](stack.csv). This changes verification boundary and
contract, not only a BTF-linkage bit. No executable is rewritten.

[BTF](btf-functions.csv) gives static/global linkage 0/1, each with one 8-byte
pointer to const/volatile 24-byte `Input` and an 8-byte integer result; only
the global has `arg:nonnull`. [Optimized signatures](optimized-signature.csv)
retain one physical pointer argument in both bodies (internal `fastcc` static,
external global), so the earlier one-visit argument-removal confound is absent.
Static loads ten functions, 770 slots/4,388 total JIT bytes: entry 708,
dispatcher 136, eight recurrences 443 each. Recurrences retain 74 slots and
zero frames. [Functions](functions.csv), [entry JIT](jit-entries.csv),
[native functions](native-functions.csv), [IR](ir.csv), [frontend](frontend.csv),
[entry comparisons](code.csv). Native entry/dispatcher sizes are 454/91 bytes;
native dispatchers tail-transfer while BPF calls and returns. No relocated/JIT
byte equality or cycle result follows from equal sizes/unlinked code.

**What it teaches:** This static caller-context boundary admits the ninth full
group while the corresponding independent global boundary exhausts caller
work. Static cost increases substantially from eight groups but leaves stock
budget room. Boundary selection changes admission despite matching generated
instructions; resource behavior must be measured with actual contracts.
No pointer-chain/field-authority model, source-level Linux annotation rule,
workstream-U decision or WK gain follows. Next question: where does this static
pointer interface first exhaust work beyond its already admitted bound 40?

**Data/raw:** `results/proto-bpf-loop-record-static-at-36-20261010/`.
This analysis and adjacent CSVs (443,671 bytes total) cover one KVM run and
host code/BTF diagnostics. Prior raw is
`results/proto-bpf-loop-record-static-at-35-20261010/` and
`results/proto-bpf-loop-record-nonnull-work-20261010/`, covered by their
[bound-35](../bpf-loop-record-static-at-35/README.md) and
[bound-40 native controls](../bpf-loop-record-nonnull-work/README.md) reports.
The earlier global-36 raw is
`results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`, analyzed
[there](../bpf-loop-record-pointer-smaller-bounds/README.md).
Compressed sources/build output, complete stock logs, KVM output, public
BPF/JIT dumps and byte-exact archived scratch remain. Only archived scratch
retires after analysis/extracts are pushed; compressed raw stays.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-36/run.py --out results/proto-bpf-loop-record-static-at-36-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-36/extract.py --out results/proto-bpf-loop-record-static-at-36-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-at-36
python3 experiments/proto/archive/loops/bpf-loop-record-static-at-36/inspect-linkage.py --out results/proto-bpf-loop-record-static-at-36-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-static-at-36
```
The last command reads retained bound-35 and bound-40 raw and new run scratch.
