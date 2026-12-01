# A smaller caller reveals the global nullable-pointer failure

**Question:** At bound 35, does an ordinary global record-pointer loop finish
caller checking and then fail independent callee checking? At bound 40 the
[ordinary and tagged callers](../bpf-loop-record-nonnull-work/README.md) both
exhausted work first; the [remainder prototype](../bpf-loop-record-pointer-remainder-boundary/README.md)
admitted the tagged form at 35.

**Setup:** Three entries at bound 35: scalar index (`o35`), ordinary pointer
(`p35`) and stock `arg:nonnull` pointer (`n35`). Global dispatchers read the
same count/seed/selector and call the same eight recurrences. Pointer callers
form `&data.inputs[index & 255]`; scalar addressing occurs inside the callee.
Four-visit countdown groups precede the remainder. Captured 64-bit count,
command pointer, volatile effects and recurrence bodies stay the same.
The ordinary/tagged pair changes BTF metadata and function names, adding no
executable null guard. This C fixture selects no automatic Linux lowering.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entries/dispatchers retain those flags. C++
libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and budgets unchanged. WK transport carries this fixture only; no
whole-image batch, canonical IR/BTF/image copy, or product/kernel edit.

**Result:** [Stock verdicts](admission.csv):

| Interface | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| scalar index | admit | 6,283 | 155 | 136 | 7 |
| ordinary pointer | reject, nullable callee read | 573,082 | 20,952 | 217 | 24 |
| nonnull pointer | admit | 576,971 | 21,024 | 275 | 24 |

All report limit 1,000,000 and `mark_read=0`. Ordinary returns -13/errno 13;
success returns zero with incidental saved errno 22. The complete 556-byte
ordinary log starts `Validating ordinary_record() func#1...`, then gives
`R1=mem_or_null(...,sz=24)` at slot 150. The callee copies R1 to R3 and rejects
slot 151, `r1 = *(u64 *)(r3 +0)`, with
`R3 invalid mem access 'mem_or_null'`. [Full failure extract](failure-trace.csv),
[log scope](log-scope.csv). There is no work-limit message. Independent global
validation starts after successful caller checking; the successful caller
trace has been discarded by the stock level-one log behavior. Aggregate work
includes that caller check and the failing callee prefix, not only two callee
instructions. No separate caller or per-function work count is claimed.

The nonnull/ordinary aggregate difference is 3,889 processed instructions,
72 total states and 58 peak states; [differences](proof-delta.csv). This
compares completed verification with a failed prefix, not two completed
proofs. The completed nonnull/scalar pair adds 570,688 instructions, 20,869
total states, 139 peak states and 17 maximum states/instruction. Scalar and
nonnull reproduce the preceding bound-35 byte/counter controls. Ordinary
bound 35 differs from its failed bound-40 predecessor only at guard immediate
bytes 76/84 and dispatcher symbol names; [historical controls](control.csv).
Thus reducing the caller bound reveals another barrier rather than making an
ordinary generic pointer safe to read independently.

All [1,152 admitted BPF cases](checks.csv) and [1,728 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Each executing form
covers counts 0–35 (576 cases), all four remainder classes, recurrence counts
0/112, two distributions dominated by targets 0/7 and four command patterns.
Every count has 32 BPF/48 native checks. [Native controls](native-control.csv)
reproduce predecessor outputs and unchanged-input flags on those domains.
Final sum/observed values and unchanged inputs/count/commands are checked;
no intermediate-write, fault, concurrency or Linux-equivalence proof.
The rejected BPF program never executes. No above-bound execution, cycles
or bounded-step re-entry timing. [Execution](execution.csv), [inputs](inputs.csv),
[permutations](permutations.csv), [commands](walks.csv).

Both pointer entries have identical 1,200 unlinked bytes, 150 slots/139
instructions, seven call sites, 13 branches, 40-byte frames and 7/5 stack
loads/stores; entry relocation tuples agree after dispatcher-name normalization.
Pointer dispatchers have identical 224 bytes/28 instructions and relocation
tuples, with zero frames, seven branches and eight calls.
[Byte comparisons](linkage-code.csv), [code](dispatch-code.csv), [ELF](elf.csv),
[stack](stack.csv). This isolates the argument contract in the pointer pair;
no executable is rewritten, and no relocated/JIT byte equality is claimed.
[BTF](btf-functions.csv) and [optimized signatures](optimized-signature.csv)
retain one global 8-byte pointer to const/volatile 24-byte `Input`; only
`nonnull_record` has `arg:nonnull`. Both return 8-byte integers.

Scalar entries have 123 slots/119 instructions and a 48-byte frame; their
index argument is a 4-byte integer. Scalar/nonnull load respectively
747/770 slots and 4,296/4,388 JIT bytes, including 596/708 entry and 156/136
dispatcher bytes. Both have ten functions; eight recurrences each retain
74 slots/443 JIT bytes and zero frames. [Functions](functions.csv),
[entry JIT](jit-entries.csv), [native functions](native-functions.csv),
[IR](ir.csv), [frontend](frontend.csv), [entry comparisons](code.csv).
Native pointer entries/dispatchers are 454/91 bytes versus scalar 366/106;
native dispatchers tail-transfer while BPF calls and returns. Ordinary BPF
has no loaded/JIT output. Success logs retain only 173/178 aggregate bytes.

**What it teaches:** Caller complexity and independent pointer contracts are
separate barriers. A smaller bound can expose the contract rejection hidden
by an earlier work limit. Nonnull call sites do not silently change a global
callee's nullable contract; a stock nonnull tag must follow actual source
behavior and every caller. This tests no typed pointer-chain, field authority,
object lifetime, workstream-U decision or WK gain. Next question: what verification
work does a static dispatcher with this unchanged pointer interface cost at 35?

**Data/raw:** `results/proto-bpf-loop-record-nullable-callee-20261010/`.
This analysis and adjacent CSVs (385,801 bytes total) cover one KVM run and
host code/BTF diagnostics. Historical raw is
`results/proto-bpf-loop-record-pointer-remainder-boundary-20261010/` and
`results/proto-bpf-loop-record-nonnull-work-20261010/`, covered by their
[bound-35](../bpf-loop-record-pointer-remainder-boundary/README.md) and
[bound-40](../bpf-loop-record-nonnull-work/README.md) analyses.
Compressed source/build output, complete stock logs, KVM output, public BPF/JIT
dumps and byte-exact archived scratch stay. Only archived scratch retires
after analysis/extracts are pushed; compressed raw is retained.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-nullable-callee/run.py --out results/proto-bpf-loop-record-nullable-callee-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-nullable-callee/extract.py --out results/proto-bpf-loop-record-nullable-callee-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-nullable-callee
python3 experiments/proto/archive/loops/bpf-loop-record-nullable-callee/inspect-linkage.py --out results/proto-bpf-loop-record-nullable-callee-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-nullable-callee
```
The last command reads the two retained predecessor runs and new run scratch.
