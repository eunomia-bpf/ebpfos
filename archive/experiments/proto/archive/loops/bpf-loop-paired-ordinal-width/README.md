# Command ordinal width in an odd-first paired loop

**Question:** Does widening only the command ordinal change stock verification
work or stack use? The [preceding prototype](../bpf-loop-paired-odd-placement/README.md)
admitted bounds 31/32/33 with an odd first visit, at a 16-byte entry frame
and substantial verification work.

**Setup:** Six C entries capture `unsigned long records = data.records & 255`,
return zero for zero or above-bound counts, perform an odd first visit when
needed, then count down `records >> 1` two-visit groups. Controls use
`unsigned` command ordinals; pairs use `unsigned long`, including the inlined
visit helper's parameter. Circular cursors stay 32-bit, captured counts and
group countdowns stay 64-bit. Only the ordinal type changes in the source.
Every visit calls one selected recurrence, adds its result and reads a volatile
command bit selecting forward or backward wrapped cursor progress. Counts
0–33 cannot overflow either ordinal; command indices remain masked with 255.
Visit order, volatile accesses and source iteration counts agree. This fixture
guard is no proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`, unrolling
disabled. Eight shared recurrence bodies compile once; their volatile writes
remain. A C++ harness uses the libbpf C API. One one-vCPU, 4-GiB KVM guest
boots the canonical image in place, with unchanged stock verifier, JIT and
budgets. Each entry loads once. Native variants run separately in the same
guest, untimed. Every valid count runs forward/backward/alternating/random
commands, recurrence counts 0/112 and dominant targets 0/7. Actual inputs,
permutations and commands are retained. An independent single-step recurrence
oracle uses a signed circular position and emits counts 0–255. Only valid
guarded counts execute; above-bound returned behavior is not tested.

Each BPF case restores the map, attaches raw `sys_enter`, calls `getpid`,
detaches and compares sum, final observed value, inputs, count and commands.
Extraction checks exact case coverage, empty sentinels and oracle periodicity.
Final snapshots do not prove every intermediate volatile write, fault,
concurrent mutation or Linux behavior. No timing, re-entry cost or WK gain.

**Result:** One completed KVM fixture on `Linux (none) 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Ordinal bits | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---:|---:|---:|---:|---:|---:|
| 32 | 31 | 657,781 | 17,185 | 697 | 45 |
| 64 | 31 | 657,775 | 17,185 | 697 | 45 |
| 32 | 32 | 805,239 | 20,675 | 681 | 48 |
| 64 | 32 | 805,233 | 20,675 | 681 | 48 |
| 32 | 33 | 805,239 | 20,675 | 681 | 48 |
| 64 | 33 | 805,233 | 20,675 | 681 | 48 |

The limit remains 1,000,000 processed instructions, with `mark_read=0`.
[Paired differences](proof-delta.csv) are exactly minus six processed
instructions and zero for every reported state count at all three bounds.
Successful logs contain only 178-byte final statistics, without detailed
states; they cannot explain the six-instruction difference or a pruning cause.
The 32-bit controls reproduce the preceding prototype's statistics.

All [3,168 BPF checks](checks.csv) and [3,168 native checks](native-checks.csv)
match the [4,096-case independent oracle](oracle.csv). Counts zero and one
each include 96 BPF and 96 native checks. See [execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv) and [commands](walks.csv).

| Generated code | 32-bit ordinal | 64-bit ordinal |
|---|---:|---:|
| Entry ELF bytes | 1,296 | 1,296 |
| Entry BPF slots / instructions | 162 / 154 | 162 / 154 |
| Entry conditional branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots including shared bodies | 754 | 754 |
| Loaded program JIT bytes | 4,309 | 4,312 |
| Entry JIT bytes | 765 | 768 |
| Compiler-reported entry frame bytes | 16 | 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 641 / 27 / 24 | 673 / 27 / 24 |

See [ELF](elf.csv), [functions](functions.csv), [JIT entries](jit-entries.csv),
[stack](stack.csv) and [native functions](native-functions.csv). All eight
recurrence bodies have zero-byte BPF frames and remain shared. Each entry has
three eight-target dispatches ordered 1,5,3,7,0,4,2,6. Static call sites do not
count executed calls: there is still one selected recurrence call per visit.

[Saved loop code](loop-code.csv) retains i32 versus i64 ordinal PHIs, additions
and command-index masks in optimized IR. BPF advances `w9` versus `r9` by two
at slot 60; slots 105/106 and 148/149/150 form masked command indices with
32-bit versus 64-bit operations. The odd-visit ordinal initialization also
moves around cursor selection at slots 48–51. Group countdown remains 64-bit,
command loads remain at slots 46/110/154, and spill locations remain -8/-16.
All pairs have equal 32 relocation records and identical text length, but
19 differing text-byte offsets, listed in the extract. This source change
therefore changes widths and instruction order together. Within either width,
bounds differ only at guard bytes 76/84 versus bound 32. These are read-only
comparisons of ordinary compiler output, not claims of loaded/JIT byte identity.
[IR](ir.csv) has three switches/five conditional branches for each variant,
with no likelihood metadata or [frontend probability calls](frontend.csv).

A preceding host-only build attempt failed before KVM: an entry-name substring
replacement accidentally changed `uint32_t` to `uinn32_t` in the harness.
The correction restored that type without changing the experiment.
[Failed-build data](failed-build.csv) records the diagnostic and zero guest
runs. Its original sources, output and generated-work archive remain under
`results/proto-bpf-loop-paired-ordinal-width-20261010/`. This is a build failure,
not a stock verifier rejection or an executed comparison.

**What it teaches:** Widening the command ordinal survives optimization here
but supplies no meaningful reduction in the large verification cost and no
stack saving. Equal BPF slot counts can still have different JIT and native
text sizes. The matched state totals and six-instruction difference do not
isolate a verifier mechanism. This bounded fixture establishes no speedup,
generic Linux lowering or WK admission improvement. A next small question is
whether advancing a command pointer instead of rebuilding masked ordinal
addresses changes work or spills in the same odd-first paired loop.

**Data/raw:** Completed run: `results/proto-bpf-loop-paired-ordinal-width-20261010-2/`.
Failed host build: `results/proto-bpf-loop-paired-ordinal-width-20261010/`.
This analysis cites both; adjacent CSVs retain their key data, together below
1 MB. Sources, compiler output, KVM output, full stock logs, public code dumps
and generated work are compressed. Compressed raw remains; byte-exact archived
uncompressed work retires only after analysis and extracts are pushed.
No canonical IR/BTF/image copy, kernel/product edit, bytecode rewrite or
whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/run.py --out results/proto-bpf-loop-paired-ordinal-width-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/extract.py --out results/proto-bpf-loop-paired-ordinal-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-ordinal-width
python3 experiments/proto/archive/loops/bpf-loop-paired-ordinal-width/inspect-loops.py --out results/proto-bpf-loop-paired-ordinal-width-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-ordinal-width
```
