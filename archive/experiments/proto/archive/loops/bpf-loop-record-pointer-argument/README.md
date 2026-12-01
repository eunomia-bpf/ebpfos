# Record-pointer arguments to an outlined dispatcher

**Question:** Can the bound-40 four-visit loop pass a record pointer to its
static or global dispatcher instead of a scalar index? Which check fails first?

**Setup:** Compared with the [scalar-index pair](../bpf-loop-four-static-dispatch/README.md),
the caller forms `&data.inputs[index & 255]`, and the noinline dispatcher takes
`const volatile struct Input *`. It reads the same count, seed and selector
and calls the same eight global recurrence bodies. Bound 40, command pointer,
four-visit countdown, remainder afterward and volatile source effects remain.
The global dispatcher is separately compiled; the static dispatcher is in the
entry's translation unit. No null guard, pointer annotation or bytecode edit.
This fixture measures a compilation boundary; it does not lower Linux functions.

Clang 18.1.3/LLVM 18, BPF v3, `-O2 -g -fno-jump-tables
-fno-strict-overflow`; native entry/dispatcher retain the same flags. C++ libbpf
harness; Python transports and extracts evidence. One one-vCPU, 4-GiB KVM guest
boots the canonical image in place: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026 x86_64`. Stock verifier, JIT and budgets unchanged. WK's helper
transports this fixture only; no whole-image batch.

**Result:** [Admission](admission.csv), [execution](execution.csv):

| Record argument / linkage | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| pointer / global | reject, instruction-work limit | 1,000,001 | 38,628 | 215 | 27 |
| pointer / static | admit | 889,951 | 42,774 | 1,741 | 60 |
| prior index / global | admit | 7,018 | 177 | 142 | 7 |
| prior index / static | admit | 919,704 | 41,760 | 1,732 | 68 |

Current loads return -7/errno 7 and 0 respectively; errno 22 saved after success
is incidental. Limit 1,000,000 and `mark_read=0` in both. The static pointer
version leaves 110,049 instructions of budget. Relative to its admitted scalar
predecessor, completed work falls 29,753, total states rise 1,014, peak rises
nine and maximum falls eight; [historical comparison](control.csv). The global
comparison and [static-minus-global table](proof-delta.csv) compare a capped
failure prefix with a completed verification, not two completed proofs.

The rejected global object's complete 72,676-byte log ends at caller slot 28,
`r6 += r1`, then `BPF program is too large. Processed 1000001 insn`.
[Selected states](failure-trace.csv) retain the initial count range 1–40, its
quotient 1–10, countdown and four pointer-call sites. Calls say `inline_record`
is global and assumed valid; there are 40 such messages in the retained log,
not an instrumented runtime call count. No independent dispatcher validation
starts before the failure; [failure scope](failure-scope.csv). The opening
`arg#0 reference type('UNKNOWN ') size cannot be determined: -22` is followed
by ordinary entry checking from `R1=ctx()`. It is not the terminal rejection.
No callee null-pointer rejection or successful global pointer admission was
observed. Successful static logging retains only 179 bytes: aggregate statistics
and the last recurrence's safe message, not a detailed successful state trace.

All [656 admitted BPF checks](checks.csv) and [1,312 separate native checks](native-checks.csv)
match the [4,096-case single-step oracle](oracle.csv). Counts 0–40, four command
patterns, recurrence counts 0/112 and target distributions dominated by 0/7
execute. Counts zero, one and 40 each have 16 BPF and 32 native checks; all four
remainder classes execute. Both native builds reproduce all 1,312 results and
unchanged-input flags from the scalar-index predecessor; [native control](native-control.csv).
Final sum/observed values and unchanged inputs/count/commands are checked.
Above-bound returns, every intermediate volatile write, faults, concurrency and
Linux behavior are not established by these bounded checks. [Inputs](inputs.csv),
[permutations](permutations.csv), [commands](walks.csv). No timings measured.

| Current generated code, matching counts for both linkages | entry | dispatcher |
|---|---:|---:|
| ELF bytes / BPF slots / instructions | 1,200 / 150 / 139 | 224 / 28 / 28 |
| BPF conditional branches / call sites | 13 / 7 | 7 / 8 |
| Compiler frame bytes / stack loads / stores | 40 / 7 / 5 | 0 / 0 / 0 |
| Native bytes / conditional branches / call sites | 454 / 7 / 7 | 91 / 7 / 0 |
| Admitted static JIT bytes / conditional branches / call sites | 708 / 13 / 7 | 136 / 7 / 8 |

[Dispatch code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native functions](native-functions.csv), [entry JIT](jit-entries.csv).
Relative to the scalar-index form, the dispatcher loses four BPF slots and 15
native bytes; the entry gains 27 slots and 88 native bytes while its frame
shrinks eight bytes. Address formation moved from one dispatcher body into
seven caller sites. These changes accompany the pointer interface and prevent
attributing the historical work difference solely to argument types.
Both native dispatchers have eight tail transfers to recurrence bodies; BPF
retains calls and returns. Two BPF-to-BPF calls per visit follow from the emitted
structure, not timing or runtime instrumentation. Static loads 770 slots and
JIT 4,388 bytes across ten functions, versus the prior 747/4,296. Its dispatcher
JIT shrinks 20 bytes while entry JIT grows 112. Eight recurrence bodies remain
74 slots/443 JIT bytes with zero compiler frames; [functions](functions.csv).
The rejected global object has no loaded/JIT output.

Within the current static/global pair, [instruction bytes](linkage-code.csv)
match exactly in each entry and dispatcher. Entry call relocations differ
(`.text` versus `inline_record`); substituting just those names for comparison
makes the tuples equal. Dispatcher relocations agree without normalization.
No executable is rewritten; this compares unlinked compiler text, not relocated
machine addresses. [Entry comparison](code.csv), [IR](ir.csv), [frontend](frontend.csv).

Host libbpf reads the fixture's own [BTF](btf-functions.csv): static dispatcher
linkage 0, global linkage 1, each with one 8-byte pointer argument to a 24-byte
`Input` struct retaining const/volatile qualifiers and an 8-byte integer return.
The retained stock source derives an ordinary global pointer as a generic
whole-record memory argument which may be null. It does not turn these source
qualifiers into field ownership. That source fact describes a later check;
this KVM failure precedes independent callee verification. No typed native
pointer-chain reads, stores or workstream-U decision are tested here.

The initial host BTF reader returned 6 after treating a `void *` pointee's type
zero as a concrete type. Handling that sentinel produces all 12 function rows;
[host diagnostic](host-reader.csv). Initial source/output and the corrected
source/output remain compressed. This extraction repair happened after KVM
and changed neither compiled fixture nor verdicts.

**What it teaches:** A smaller outlined dispatcher can require a larger caller
and lose global verification's work benefit when passed a record pointer.
Matching code within this pair does not imply matching verifier work. Check the
first failing phase before attributing rejection to a pointer contract: this
run does not reach the expected nullable-callee check. Next question: does a
one-visit global pointer control reach that check, and what stock contract
would describe its source-valid nonnull argument?

**Data/raw:** `results/proto-bpf-loop-record-pointer-argument-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover one KVM run, host
code/BTF diagnostics and the reader repair. Historical raw
`results/proto-bpf-loop-four-static-dispatch-20261010/` is analyzed by its linked
report. Compressed sources, compiler/KVM output, complete stock logs, public
BPF/JIT dumps, BTF extracts and byte-exact archived scratch remain. Scratch is
retired only after this analysis and CSVs are pushed; compressed raw is retained.
No canonical IR/BTF/image copy, product/kernel change or WK admission credit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-argument/run.py --out results/proto-bpf-loop-record-pointer-argument-NEW
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-argument/extract.py --out results/proto-bpf-loop-record-pointer-argument-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-argument
python3 experiments/proto/archive/loops/bpf-loop-record-pointer-argument/inspect-linkage.py --out results/proto-bpf-loop-record-pointer-argument-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-record-pointer-argument
```
The final command needs retained scalar-index raw and the new run's scratch.
