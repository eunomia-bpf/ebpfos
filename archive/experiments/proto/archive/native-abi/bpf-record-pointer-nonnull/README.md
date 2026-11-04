# One-visit record pointers and the stock nonnull contract

**Question:** After removing caller loop complexity, does an unannotated global
record pointer admit, and can stock BTF express the caller's nonnull argument?
The [bound-40 predecessor](../../loops/bpf-loop-record-pointer-argument/README.md) exhausted
caller work before independent callee verification.

**Setup:** Three bound-one entries use the same count/seed/selector reads and
eight global recurrence bodies: ordinary global dispatcher (`o1`), static
noinline dispatcher (`s1`), and global dispatcher with parameter declaration tag
`arg:nonnull` (`n1`). Every source-valid call supplies `&data.inputs[0]`.
The tag uses the stock interface; no null branch or executable rewrite. Native
builds omit this BPF metadata attribute. LLVM removes the now-unreachable
four-visit outer loop and specializes the static callee as described below.
This fixture does not lower Linux functions or repair a WK failure.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; same native entry/dispatcher flags. C++ libbpf harness.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place: Linux 7.1.8
#10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier, JIT and budgets
unchanged; WK helper transports this fixture only, with no whole-image batch.

**Result:** [Stock verdicts](admission.csv):

| Dispatcher | Verdict | Processed instructions | Total / peak states | Max states/instruction |
|---|---|---:|---:|---:|
| global, unannotated | reject, nullable memory read | 20 | 2 / 2 | 0 |
| global, `arg:nonnull` | admit | 3,909 | 74 / 74 | 4 |
| static, specialized | admit | 3,936 | 77 / 77 | 4 |

All have limit 1,000,000 and `mark_read=0`. Rejection returns -13/errno 13;
success returns zero, with incidental saved errno 22. The complete 529-byte
[failure log](failure-trace.csv) starts `Validating inline_record() func#1`,
initializes `R1=mem_or_null(id=1,sz=24)`, copies it to R3, and rejects the first
record load at slot 16: `R3 invalid mem access 'mem_or_null'`.
[Failure scope](failure-scope.csv) separates this from the predecessor's caller
budget failure. Successful caller traces have been discarded at the callee
check; no caller-assumption message remains in this log. Aggregate work is not
a per-function work count. Success logs are 171 bytes each, retaining statistics
and the last recurrence's safe message, without detailed successful state traces.
[Proof differences](proof-delta.csv) include failed prefixes versus completed
checks and therefore do not compare two completed proofs.

All [64 admitted BPF cases](checks.csv) and [96 native cases](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Executed visit
counts are zero and one, with four command patterns, recurrence counts 0/112,
and distributions dominated by target 0/7. Zero and one each have 32 BPF and
48 native checks. The one-visit cases actually select only targets 0 and 7;
[runtime target extract](runtime-targets.csv). The other six targets remain in
the verified closure but are not executed by this control. Native outputs match
the predecessor's corresponding zero/one cases; [native control](native-control.csv).
Final sum/observed values and unchanged inputs/count/commands are checked;
these snapshots establish no intermediate-write, fault, concurrency or general
Linux equivalence. No above-bound execution or timing. [Execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv), [commands](walks.csv).

| Generated code | global entry, both forms | global dispatcher, both forms | static entry | static dispatcher |
|---|---:|---:|---:|---:|
| BPF slots / instructions | 15 / 13 | 28 / 28 | 13 / 12 | 29 / 28 |
| Conditional branches / call sites | 2 / 1 | 7 / 8 | 2 / 1 | 7 / 8 |
| Native bytes | 56 | 91 | 53 | 95 |
| Admitted JIT bytes | 98 (`n1`) | 136 (`n1`) | 88 | 143 |

[Code](dispatch-code.csv), [ELF](elf.csv), [native functions](native-functions.csv),
[entry JIT](jit-entries.csv). All fourteen compiler frames are zero bytes;
[stack](stack.csv). Native dispatchers retain eight tail transfers; BPF retains
calls and returns. The nonnull program loads 635 slots/3,778 JIT bytes, static
634/3,775, each across ten functions. Eight recurrence bodies retain 74 slots
and 443 JIT bytes each; [functions](functions.csv). Rejected code has no JIT.
[IR](ir.csv), [frontend](frontend.csv), [entry comparisons](code.csv).

The two global dispatchers have exactly equal unlinked instruction bytes and
relocation tuples. Their entries have equal instruction bytes; call relocation
names differ, and tuples agree after substituting those names for comparison
only; [linkage comparison](linkage-code.csv). Thus the global pair changes
metadata, not executable operations. No loaded or relocated byte equality is
claimed. [BTF](btf-functions.csv) retains one 8-byte pointer to a 24-byte const/
volatile `Input` and an 8-byte integer return in both; only `nonnull_record`
has the parameter tag. Stock source retained in raw derives a generic memory
argument and removes nullable status for this tag. The caller's immediate
map-value address satisfies that contract. This is not native typed-pointer
chain reading or field write authority, and no nullable-call negative executes.

**Compiler fact:** optimized static IR has zero physical parameters and reads
record zero through a global-data relocation, while emitted BTF retains the
original one-pointer debug prototype; [signature comparison](optimized-signature.csv).
Its code differs from both global forms. Static admission is consequently not
a comparison of identical physical pointer interfaces. No metadata repair is
performed; the record's volatile reads and writes remain in compiled code.

**What it teaches:** The ordinary global pointer contract includes null even
when this caller supplies a valid record. A source-justified stock nonnull
contract admits the global read without runtime checks or added instructions.
Static specialization and retained debug prototypes must be measured separately.
This supplies no compiler rule for arbitrary Linux pointers or WK gain. Next
question: does the nonnull tag affect caller work at bound 40, where the
unannotated pointer interface previously exhausted the budget?

**Data/raw:** `results/proto-bpf-record-pointer-nonnull-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover one KVM run and host
code/BTF diagnostics. Historical raw `results/proto-bpf-loop-record-pointer-argument-20261010/`
is analyzed by its linked report. Compressed source/build output, complete
stock logs, KVM output, public BPF/JIT dumps and byte-exact archived scratch
remain. Scratch retires only after this analysis and extracts are pushed;
compressed raw is retained. No canonical IR/BTF/image copy or product/kernel edit.

```sh
python3 archive/experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/run.py --out results/proto-bpf-record-pointer-nonnull-NEW
python3 archive/experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/extract.py --out results/proto-bpf-record-pointer-nonnull-NEW --csv-dir archive/experiments/proto/archive/native-abi/bpf-record-pointer-nonnull
python3 archive/experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/inspect-linkage.py --out results/proto-bpf-record-pointer-nonnull-NEW --csv-dir archive/experiments/proto/archive/native-abi/bpf-record-pointer-nonnull
```
The final command needs retained predecessor raw and the new run's scratch.
