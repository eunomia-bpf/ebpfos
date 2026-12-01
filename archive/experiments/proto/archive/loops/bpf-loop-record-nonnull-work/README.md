# Nonnull record contracts and bound-40 caller work

**Question:** Does stock `arg:nonnull`, which admitted the [one-visit global
record read](../../native-abi/bpf-record-pointer-nonnull/README.md), reduce verifier work when
the bound-40 caller loop is restored?

**Setup:** Three entries retain the same four-visit countdown, remainder last,
command pointer and masked record index. Dispatch is static (`s40`), ordinary
global (`o40`), or global with the stock parameter tag `arg:nonnull` (`n40`).
Each dispatcher reads count/seed/selector and calls the same eight global
recurrences. The caller supplies an in-bounds map-value record pointer.
The tagged form adds no runtime branch; native builds omit the BPF metadata
attribute. No source-null guard or executable rewriting. This fixture is not
Linux lowering or a repair for a WK failure.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entry/dispatcher retain these flags. C++ libbpf
harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in place:
Linux 7.1.8 #10 SMP PREEMPT, built Tue Oct 6 18:08:32 UTC 2026. Stock verifier,
JIT and limits unchanged. WK helper transports only this fixture; no whole-image batch.

**Result:** [Admission](admission.csv), [global comparison](global-work-comparison.csv):

| Dispatch | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| global, unannotated | reject, caller work limit | 1,000,001 | 38,628 | 215 | 27 |
| global, `arg:nonnull` | reject, caller work limit | 1,000,001 | 38,628 | 215 | 27 |
| static | admit | 889,951 | 42,774 | 1,741 | 60 |

Both global loads return -7/errno 7; static returns zero, with incidental saved
errno 22. All report limit 1,000,000 and `mark_read=0`. Global work/state counters
and failure tails are exactly equal. These are capped failed prefixes, not
completed global proofs. [Static-minus-global differences](proof-delta.csv)
therefore do not compare two completed verifications. The static form leaves
110,049 processed instructions of budget.

Both global logs end at caller slot 28, `r6 += r1`, followed by `BPF program is
too large. Processed 1000001 insn`. [Selected failure states](failure-trace.csv)
retain the initial count range 1–40, quotient 1–10, countdown and four pointer
call sites. Each complete log contains 40 dispatcher-assumed-valid messages,
and no independent dispatcher validation or invalid-memory message;
[failure scope](failure-scope.csv). Those messages are retained proof traces,
not runtime invocation counts. The full logs are 72,676/72,716 bytes. The tag's
later callee contract is not reached in this run. Their opening `UNKNOWN`
entry-prototype size message precedes ordinary `R1=ctx()` checking and is not
the terminal failure. Static success retains 179 bytes of aggregate statistics
and the last recurrence's safe message, without a detailed successful trace.
[Historical controls](control.csv) reproduce the predecessor's ordinary-global
and static entry bytes, relocations and every work/state counter exactly.

All [656 admitted BPF cases](checks.csv) and [1,968 native cases](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Visit counts 0–40, four
command patterns, recurrence counts 0/112 and target distributions dominated by
0/7 execute. Counts zero, one and 40 each have 16 BPF and 48 native checks;
all four remainder classes execute. All three native forms reproduce the
predecessor's corresponding results and unchanged-input flags;
[native controls](native-control.csv). Final sum/observed values and unchanged
inputs/count/commands are checked; these bounded snapshots do not establish
all intermediate writes, faults, concurrency or Linux equivalence. Rejected
programs never execute. No above-bound execution, cycles or re-entry timing.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv).

| Generated code, same counts in all three forms | entry | dispatcher |
|---|---:|---:|
| ELF bytes / BPF slots / instructions | 1,200 / 150 / 139 | 224 / 28 / 28 |
| Conditional branches / direct call sites | 13 / 7 | 7 / 8 |
| Compiler frame bytes / stack loads / stores | 40 / 7 / 5 | 0 / 0 / 0 |
| Native bytes / conditional branches / call sites | 454 / 7 / 7 | 91 / 7 / 0 |
| Admitted static JIT bytes / branches / call sites | 708 / 13 / 7 | 136 / 7 / 8 |

[Code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native functions](native-functions.csv), [entry JIT](jit-entries.csv).
Native dispatchers retain eight direct tail transfers; BPF retains calls and
returns. Static loads 770 slots/4,388 JIT bytes across ten functions, including
eight 74-slot/443-byte recurrence bodies; [functions](functions.csv).
Both rejected globals have no loaded/JIT output. [IR](ir.csv), [frontend](frontend.csv),
[entry comparison](code.csv).

All dispatchers have exactly equal unlinked instruction bytes and relocation
tuples. Entry bytes are equal, with call relocations naming `.text`,
`inline_record` or `nonnull_record`; tuples agree after substituting only those
names for comparison, with no executable edit; [linkage comparison](linkage-code.csv).
This is not relocated or JIT byte equality. [BTF](btf-functions.csv) retains
one 8-byte pointer to const/volatile 24-byte `Input`, integer return and linkage
0/1/1; only `nonnull_record` has `arg:nonnull`. Unlike the one-visit static
control, all three optimized definitions retain a physical pointer parameter;
[signatures](optimized-signature.csv). Thus this static/global code comparison
has no constant-argument specialization. No native typed-pointer chains,
field write authority or workstream-U decision is tested.

**What it teaches:** The nonnull contract solves the isolated callee-read
problem but does not reduce this loop caller's verification work. Callee
contracts and caller proof cost are separate obligations, even with equal
instructions. This result neither weakens stock limits nor selects a Linux
lowering. Next question: at which smaller four-visit bound does the tagged
global caller complete, and how much work does its record-pointer interface
cost relative to scalar addressing?

**Data/raw:** `results/proto-bpf-loop-record-nonnull-work-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover one KVM run and host
code/BTF diagnostics. Historical raw `results/proto-bpf-loop-record-pointer-argument-20261010/`
is analyzed by its linked [report](../bpf-loop-record-pointer-argument/README.md).
Compressed source/build output, complete stock logs, KVM output, public BPF/JIT
dumps and byte-exact archived scratch remain. Scratch retires only after this
analysis and extracts are pushed; compressed raw is retained. No canonical
IR/BTF/image copy, product/kernel change or WK admission credit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-nonnull-work/run.py --out results/proto-bpf-loop-record-nonnull-work-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-nonnull-work/extract.py --out results/proto-bpf-loop-record-nonnull-work-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-nonnull-work
python3 experiments/proto/archive/loops/bpf-loop-record-nonnull-work/inspect-linkage.py --out results/proto-bpf-loop-record-nonnull-work-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-nonnull-work
```
The final command needs retained bound-40 predecessor raw and the new run's scratch.
