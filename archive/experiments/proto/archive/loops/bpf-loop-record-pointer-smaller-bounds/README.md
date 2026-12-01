# Nonnull record pointers at eight and nine loop groups

**Question:** Does the global record-pointer caller complete at bounds 32 or 36,
and how much verification work does that interface cost compared with a scalar
index? The [bound-40 control](../bpf-loop-record-nonnull-work/README.md) exhausted
caller work even with the stock `arg:nonnull` contract.

**Setup:** Four entries pair nonnull global record-pointer dispatch (`n32`,
`n36`) with scalar-index global dispatch (`o32`, `o36`). The pointer caller
forms `&data.inputs[index & 255]`; the index dispatcher forms that address
inside its own body. Both read count/seed/selector and call the same eight
recurrences. All retain four-visit countdown groups, remainder last, command
pointer and volatile effects. The pointer contract is a stock BTF parameter
tag, with no runtime null branch. This changes the call interface/address
placement, not record values; it is a fixture, not an automatic Linux lowering.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries/dispatchers retain those flags. C++ libbpf
harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and budgets unchanged. WK helper transports this fixture only; no whole-image batch.

**Result:** [Stock verdicts](admission.csv):

| Interface / bound | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| index / 32 | admit | 6,283 | 155 | 136 | 7 |
| nonnull pointer / 32 | admit | 576,971 | 21,024 | 275 | 24 |
| index / 36 | admit | 6,619 | 164 | 137 | 7 |
| nonnull pointer / 36 | reject, caller work limit | 1,000,001 | 35,014 | 226 | 30 |

All report limit 1,000,000 and `mark_read=0`; rejection returns -7/errno 7,
success zero with incidental saved errno 22. The bound-32 pointer/index pair
compares completed verifications: pointer work +570,688, total states +20,869,
peak +139 and maximum +17; [differences](proof-delta.csv). The pointer leaves
423,029 instructions of budget. The bound-36 comparison is a capped failed
prefix versus a completed check, not two completed proofs. Bounds 33–35 are
unmeasured; this is not an exact admission threshold or monotonicity proof.

The complete 64,532-byte pointer-36 log ends at caller slot 124, `r1 += r2`,
after scaling masked record index 21 by 24 to offset 504, followed by
`BPF program is too large. Processed 1000001 insn`. [Selected states](failure-trace.csv)
retain the count guard, countdown and record-call sites. No independent
`nonnull_record` validation starts before failure; [log scope](log-scope.csv).
The opening `UNKNOWN` entry-prototype size diagnostic precedes ordinary
`R1=ctx()` checking and is not the final failure. Success logs retain only
173/178/173 bytes of aggregate statistics and the last recurrence's safe
message; no detailed successful trace or per-function work count is claimed.

All [1,648 admitted BPF cases](checks.csv) and [2,240 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Each bound-32 entry
checks counts 0–32 (528 cases); each bound-36 native entry checks 0–36 (592),
and only scalar BPF executes at that bound. Four command patterns, recurrence
counts 0/112 and distributions dominated by 0/7 run. Counts zero, one and 32
each have 48 BPF/64 native checks; count 36 has 16 BPF/32 native checks. All
four remainder classes execute in every admitted form. [Native controls](native-control.csv)
reproduce corresponding predecessor outputs and unchanged-input flags.
Final sum/observed values and unchanged inputs/count/commands are checked;
these bounded snapshots establish no intermediate-write, fault, concurrency
or Linux-equivalence proof. Rejected programs never execute. No above-bound
execution, cycles or bounded-step re-entry timing. [Execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv), [commands](walks.csv).

| Generated code at both bounds | index entry | pointer entry | index dispatcher | pointer dispatcher |
|---|---:|---:|---:|---:|
| BPF slots / instructions | 123 / 119 | 150 / 139 | 32 / 31 | 28 / 28 |
| Branches / call sites | 13 / 7 | 13 / 7 | 7 / 8 | 7 / 8 |
| Compiler frame bytes | 48 | 40 | 0 | 0 |
| Stack loads / stores | 9 / 6 | 7 / 5 | 0 / 0 | 0 / 0 |
| Native bytes | 366 | 454 | 106 | 91 |
| Admitted JIT bytes | 596 | 708 (`n32`) | 156 | 136 (`n32`) |

[Code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native functions](native-functions.csv), [entry JIT](jit-entries.csv).
The completed bound-32 pair adds 23 loaded slots and 92 total JIT bytes for
the pointer interface, while reducing the caller frame eight bytes. Moving
address formation to seven caller sites makes the entry larger and dispatcher
smaller; it does not isolate argument-type checking from changed instructions.
Native dispatchers retain eight tail transfers; BPF retains calls and returns.
Index programs load 747 slots/4,296 JIT bytes, pointer-32 770/4,388, each across
ten functions. Eight recurrences retain 74 slots/443 JIT bytes and zero compiler
frames; [functions](functions.csv). Pointer-36 has no loaded/JIT output.
[IR](ir.csv), [frontend](frontend.csv), [entry comparisons](code.csv).

Within either interface, [unlinked entry comparisons](linkage-code.csv) differ
only at guard immediate bytes 76 and 84 between bounds 32 and 36; relocation
tuples agree. The same two bytes distinguish each entry from its bound-40
predecessor, with equal relocation tuples; [historical controls](control.csv).
Pointer/index entries have different bytes and call interfaces. No executable
is rewritten and no relocated/JIT byte equality is claimed. [BTF](btf-functions.csv)
and [optimized signatures](optimized-signature.csv) retain one 4-byte integer
index or one 8-byte pointer to const/volatile 24-byte `Input`; both helpers are
global and return 8-byte integers. Only the pointer has `arg:nonnull`.
No native typed-pointer chains, field authority or workstream-U decision is tested.

**What it teaches:** The nonnull record interface completes at eight full groups
but loses admission at nine in this measured configuration. Scalar addressing
admits both with much less work. Smaller callee code and a smaller frame do not
predict lower caller proof cost. This selects no Linux lowering or WK gain.
Next question: which of the unmeasured bounds 33–35 first changes this result?

**Data/raw:** `results/proto-bpf-loop-record-pointer-smaller-bounds-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover one KVM run and host
code/BTF diagnostics. Historical raw is
`results/proto-bpf-loop-record-nonnull-work-20261010/` and
`results/proto-bpf-loop-four-static-dispatch-20261010/`, analyzed by their
[respective](../bpf-loop-record-nonnull-work/README.md)
[reports](../bpf-loop-four-static-dispatch/README.md). Compressed source/build
output, complete stock logs, KVM output, public BPF/JIT dumps and byte-exact
archived scratch remain. Scratch retires only after analysis/extracts are pushed;
compressed raw is retained. No canonical IR/BTF/image copy or product/kernel edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds/run.py --out results/proto-bpf-loop-record-pointer-smaller-bounds-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds/extract.py --out results/proto-bpf-loop-record-pointer-smaller-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds/inspect-linkage.py --out results/proto-bpf-loop-record-pointer-smaller-bounds-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-smaller-bounds
```
The last command needs retained bound-40 predecessor raw and new run scratch.
