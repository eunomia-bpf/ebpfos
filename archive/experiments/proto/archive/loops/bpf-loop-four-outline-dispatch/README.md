# Outlining record dispatch from a four-visit loop

**Question:** Does moving eight-target record dispatch into a global function
verified against scalar arguments admit the bound-40 remainder-last loop, and
what does that cost in calls, code and stack? The [preceding prototype](../bpf-loop-four-tenth-group/README.md)
rejected this bound at the stock work limit.

**Setup:** Two entries have the same bound 40: `l40` retains inline record
selection; `o40` calls a global `noinline` record function. The outlined function
masks its 32-bit scalar index by 255, reads count/seed/selector, then directly
calls one of the same eight recurrence bodies. Its return is a 64-bit scalar.
Both forms retain the same volatile reads/writes, masked 64-bit visit count,
command pointer, four visits per countdown group, remainder afterward and
zero/above-bound returns. All visits and their effects retain source order.
Only record selection moves across the call boundary. This is a bounded fixture,
not a kernel function, automatic lowering or a WK failure repair.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables -fno-strict-overflow`,
unrolling disabled; separate native entry and dispatch builds use the same
flags. C++ libbpf harness. One one-vCPU, 4-GiB KVM guest boots the canonical
image in place. Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32
UTC 2026 x86_64`. Stock verifier/JIT/budgets unchanged. WK's helper transports
this fixture only; no whole-image batch.

**Result:** [Stock verdicts](admission.csv):

| Record dispatch | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---|---:|---:|---:|---:|
| inline | work limit | 1,000,001 | 36,846 | 1,425 | 52 |
| global noinline | admit | 7,018 | 177 | 142 | 7 |

Limit 1,000,000 and `mark_read=0` in both. Inline fails with `rc=-7`, errno 7,
`BPF program is too large. Processed 1000001 insn`. The outlined load returns
zero; its saved errno 22 is incidental. [The control](control.csv) reproduces
preceding bound-40 unlinked text, relocations and all work/state counters exactly.
[Outlined minus inline](proof-delta.csv) records processed -992,983, total states
-36,669, peak -1,283 and maximum -45. The rejected count covers a stopped prefix,
so this is not an exact comparison of completed verification costs.

All [656 admitted BPF checks](checks.csv) and [1,312 separate native checks](native-checks.csv)
match the [4,096-case independent single-step oracle](oracle.csv). BPF executes
only the outlined form; native executes both, counts 0 through 40. Four command
patterns, recurrence counts 0/112 and target distributions dominated by 0/7
are covered. Zero, one and maximum counts each have 16 BPF and 32 native checks;
all four remainder classes execute. Rejected BPF never executes and above-bound
returns are not executed. Checks compare final sum/observed value and unchanged
inputs/count/commands. Final snapshots do not prove every intermediate volatile
write, faults, concurrency or Linux behavior. [Execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv), [commands](walks.csv).
No cycles, elapsed runtime or bounded-step re-entry cost measured.

| Generated code | inline entry | outlined entry | global dispatch |
|---|---:|---:|---:|
| ELF bytes / BPF slots / instructions | 2,640 / 330 / 319 | 984 / 123 / 119 | 256 / 32 / 31 |
| BPF conditional branches / direct call sites | 62 / 56 | 13 / 7 | 7 / 8 |
| Compiler frame bytes / static stack loads / stores | 40 / 15 / 7 | 48 / 9 / 6 | 0 / 0 / 0 |
| Native bytes / conditional branches / direct call sites | 1,323 / 56 / 56 | 366 / 7 / 7 | 106 / 7 / 0 |
| JIT bytes / conditional branches / direct call sites | unavailable | 596 / 13 / 7 | 156 / 7 / 8 |

[Outlining code](outlining-code.csv), [ELF](elf.csv), [stack](stack.csv),
[native text](native-functions.csv), [entry JIT](jit-entries.csv).
Native dispatch instead has eight direct tail transfers to recurrence bodies,
four conditional and four unconditional. The BPF JIT retains eight call sites
and its own return. Source/emitted call structure adds a dispatch call for each
visit: at count 40, 80 BPF-to-BPF calls instead of 40 in the inline source
structure. These are derived dynamic counts, not instrumented call counts or
measured CPU costs. Call depth gains one edge. Fewer static call sites do not
mean fewer executed calls. Compiler frame size increases by eight bytes even
though static stack load/store counts decrease; frame bytes are not native
machine stack depth.

The outlined program loads 747 slots and JIT 4,296 total bytes across ten
functions; [functions](functions.csv). The eight recurrence bodies retain 74
slots/443 JIT bytes and zero-byte compiler frames each. Inline bound 40 has no
loaded/JIT size; its ELF entry plus those bodies would occupy 922 slots before
any verifier changes. Outlined entry plus dispatch reduces ordinary compiler
text by 175 slots (1,400 bytes). There is no JIT-size comparison for the rejected
program. [IR](ir.csv)/[frontend](frontend.csv): seven entry dispatch switches
become zero, with one switch in the global dispatch; entry IR conditional
branches remain seven and no probability hints are added.

[Fixture BTF](btf-functions.csv), read on the host through libbpf, confirms
`inline_record` has global linkage 1, one 4-byte integer argument and an 8-byte
integer return. Its scalar index is checked inside the callee, not supplied as
a caller range assumption. Stock source saved in raw shows global calls check
argument types, then verify each reachable global function independently;
non-void global returns become unknown scalars in callers. The successful
173-byte level-one log retains only final statistics and the last recurrence's
safe message, not a dispatch state trace. We do not claim per-function work
counts. Outlining changes both code shape and the verification boundary; this
pair does not isolate their individual contribution. An initial host BTF reader
used an enum name as a function and failed compilation; corrected `btf_vlen`
reads linkage. [Build verdicts](toolchain.csv) and raw preserve both attempts.
The host reader ran after the successful KVM experiment and did not alter it.

**What it teaches:** A real global function boundary admits this previously
rejected finite loop with stock limits. It trades extra runtime calls and a
larger caller frame for smaller text and much less measured verification work.
Native tail transfers and BPF calls differ, so code size cannot establish cycle
cost. No generic Linux lowering or WK admission gain follows. Next question:
does a static noinline dispatcher, verified in caller context, obtain the same
admission as a global dispatcher?

**Data/raw:** `results/proto-bpf-loop-four-outline-dispatch-20261010/`; this
analysis and adjacent CSVs (together below 1 MB) cover one KVM run and host
code/BTF diagnostics. Historical comparisons cite
`results/proto-bpf-loop-four-tenth-group-20261010/`, analyzed by its report.
Compressed source snapshots, compiler/KVM output, complete stock logs, public
BPF/JIT dumps, BTF extracts, failed host build and archived work remain. Archive
scratch retires only after analysis and extracts are pushed. No canonical
IR/BTF/image copy, kernel/product edit or bytecode rewriting.

```sh
python3 experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/run.py --out results/proto-bpf-loop-four-outline-dispatch-NEW
python3 experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/extract.py --out results/proto-bpf-loop-four-outline-dispatch-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-outline-dispatch
python3 experiments/proto/archive/loops/bpf-loop-four-outline-dispatch/inspect-outlining.py --out results/proto-bpf-loop-four-outline-dispatch-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-four-outline-dispatch
```
The last command also needs retained preceding raw and current run scratch.
