# Static versus global record dispatch in a four-visit loop

**Question:** Is factoring eight-target dispatch sufficient to admit the
bound-40 loop, or is independent global-function verification necessary? The
[preceding prototype](../bpf-loop-four-outline-dispatch/README.md) admitted global
outlined dispatch and rejected inline dispatch, changing both factoring and the
verification boundary. This pair compares static and global noinline dispatch.

**Setup:** `o40` repeats the global control; `s40` uses a static noinline function
in the entry's translation unit. Both callees mask a 32-bit scalar index by 255,
read count/seed/selector, call one of the same eight global recurrence bodies
and return a 64-bit scalar. Both entries retain bound 40, a masked 64-bit visit
count, command pointer, four visits per countdown group, remainder afterward,
zero/above-bound returns and source-order volatile effects. The global body is
unchanged; the static body has the same source operations. Only ordinary C
compilation is used. This bounded fixture supplies no automatic Linux lowering
or WK failure repair.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entry/dispatch builds retain the same flags.
C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical image in
place: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026 x86_64`.
Stock verifier/JIT/budgets unchanged. WK's helper transports only this fixture;
no whole-image batch.

**Result:** [Stock verdicts](admission.csv):

| Dispatch linkage | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| global | admit | 7,018 | 177 | 142 | 7 |
| static | admit | 919,704 | 41,760 | 1,732 | 68 |

Both return zero, limit 1,000,000 and `mark_read=0`; saved errno 22 is incidental.
[Static minus global](proof-delta.csv): work +912,686, total states +41,583,
peak +1,590, maximum +61, with zero loaded/JIT size deltas. Both verifications
complete, so this compares completed measured work. Static leaves 80,296
instructions of budget; global leaves 992,982. [The global control](control.csv)
reproduces preceding text, relocations and all work/state counters exactly.
Factoring alone suffices at this bound; independent global verification is not
necessary for this admission, but greatly reduces the work measured here.

All [1,312 admitted BPF checks](checks.csv) and [1,312 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). Both forms
execute valid counts 0–40, four command patterns, recurrence counts 0/112 and
target distributions dominated by 0/7. Counts zero, one and 40 each have 32 BPF
and 32 native checks; all four remainder classes execute in each form.
Above-bound returns are not executed. Checks compare final sum/observed value
and unchanged inputs/count/commands; final snapshots do not prove every
intermediate volatile write, faults, concurrency or Linux behavior.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv),
[commands](walks.csv). No cycles or bounded-step re-entry cost measured.

| Generated code, identical counts within each pair | entry | dispatcher |
|---|---:|---:|
| ELF bytes / BPF slots / instructions | 984 / 123 / 119 | 256 / 32 / 31 |
| BPF conditional branches / direct call sites | 13 / 7 | 7 / 8 |
| Compiler frame bytes / static stack loads / stores | 48 / 9 / 6 | 0 / 0 / 0 |
| Native bytes / conditional branches / direct call sites | 366 / 7 / 7 | 106 / 7 / 0 |
| JIT bytes / conditional branches / direct call sites | 596 / 13 / 7 | 156 / 7 / 8 |

[Dispatch code](dispatch-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native text](native-functions.csv), [entry JIT](jit-entries.csv).
Both native dispatchers have eight direct tail transfers to recurrence bodies;
the BPF JIT retains eight calls and a return. Emitted structure derives two
BPF-to-BPF calls per visit, 80 at count 40, in both forms. This is not an
instrumented dynamic call count or timing. Both programs load 747 slots and
JIT 4,296 total bytes across ten functions. The eight recurrence bodies retain
74 slots/443 JIT bytes and zero-byte compiler frames each; [functions](functions.csv).
[IR](ir.csv)/[frontend](frontend.csv): each entry has zero switches and seven
conditional branches, each dispatcher one switch and zero conditional branches;
no probability hints. Entry-only IR and disassembly sections are counted
separately from the static function in the same module/object.

[Linkage/code comparison](linkage-code.csv): entry instruction bytes are exactly
equal, but call relocations name `.text` versus `inline_record`. Replacing only
those names with a common role for comparison makes relocation tuples equal.
Dispatcher instruction bytes and relocations are equal without normalization.
No executable bytes are changed; equality applies to unlinked compiler text,
not relocated loaded instructions or machine-code addresses. [Current entry comparison](code.csv).
Host libbpf reads [fixture BTF](btf-functions.csv): `static_record` has linkage
0 and `inline_record` linkage 1; both have one 4-byte integer argument and an
8-byte integer return. The eight recurrence bodies remain global in both forms.

Stock source retained in raw explains separate verification of reachable global
functions versus caller-context checking of static calls. With matching emitted
code, the work difference measures this linkage choice in the fixture. It is
consistent with repeated caller-context dispatch analysis, but no particular
state-pruning mechanism or per-function work count is established. Successful
level-one logs contain only 173/179-byte statistics and the last recurrence's
safe message; no detailed successful state trace is claimed.

**What it teaches:** Static outlining can rescue this rejected bound without
independent verification of the dispatcher. Global linkage then supplies much
more work headroom while keeping emitted code, frames and measured loaded/JIT
sizes equal. Sharing executable text and sharing verification work are distinct.
Neither this work gap nor equal code size establishes equal cycles. No generic
Linux or WK gain follows. Next question: where does the static outlined form
exhaust work when the guard permits an eleventh full group?

**Data/raw:** `results/proto-bpf-loop-four-static-dispatch-20261010/`; this
analysis and adjacent CSVs (together below 1 MB) cover one KVM run and host
code/BTF diagnostics. Historical comparisons cite
`results/proto-bpf-loop-four-outline-dispatch-20261010/`, analyzed by its report.
Compressed source snapshots, compiler/KVM output, complete stock logs, public
BPF/JIT dumps, BTF extracts and archived work remain. Byte-exact archived scratch
retires only after analysis and extracts are pushed. No canonical IR/BTF/image
copy, kernel/product edit, bytecode rewriting or verifier-budget change.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-static-dispatch/run.py --out results/proto-bpf-loop-four-static-dispatch-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-static-dispatch/extract.py --out results/proto-bpf-loop-four-static-dispatch-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-static-dispatch
python3 experiments/proto/archive/loops/bpf-loop-four-static-dispatch/inspect-linkage.py --out results/proto-bpf-loop-four-static-dispatch-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-static-dispatch
```
The last command also needs retained preceding raw and current run scratch.
