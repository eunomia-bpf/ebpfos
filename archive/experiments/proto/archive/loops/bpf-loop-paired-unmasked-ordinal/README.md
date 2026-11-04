# Unmasked ordinals versus explicit command pointers

**Question:** Does an unmasked 64-bit command ordinal compile to the advancing
pointer code found in the [preceding prototype](../bpf-loop-paired-command-pointer/README.md)?

**Setup:** Six C entries at bounds 31/32/33 capture `unsigned long records =
data.records & 255`, return zero for zero or above-bound counts, perform an
odd first visit when needed, then count down `records >> 1` two-visit groups.
Controls initialize a volatile byte pointer at `data.commands`, load through
it and advance after each visit. Pairs use an unsigned long ordinal initialized
to zero, load `data.commands[ordinal]` without a mask, then increment it.
The visit helper accepts the corresponding type. At most 33 commands are
read, so indices 0–32 and final pointer advances remain within the 256-byte
array. Source visit order, volatile reads and recurrence writes agree.
Circular cursor arithmetic stays 32-bit; count/group countdown stay 64-bit.
This fixture guard is no proposed bound on Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`, unrolling
disabled. Eight shared recurrence bodies compile once with their volatile
writes. A C++ harness uses the libbpf C API. One one-vCPU, 4-GiB KVM guest
boots the canonical image in place, with unchanged stock verifier, JIT and
budgets. Each entry loads once. Native variants execute separately in the
same guest, untimed. Every valid count runs four command patterns
(forward/backward/alternating/pseudorandom), recurrence counts 0/112 and
dominant targets 0/7. Actual inputs, permutations and commands are saved.
An independent single-step recurrence oracle uses a signed circular position
and emits all counts 0–255. Above-bound returns are not executed.

Each BPF case restores the map, attaches raw `sys_enter`, calls `getpid`,
detaches and compares sum, final observed value and unchanged inputs, count
and commands. Extraction checks exact case coverage, empty sentinels and
oracle periodicity. Final snapshots do not prove every intermediate volatile
write, fault, concurrent mutation or Linux behavior. No timing or re-entry cost.

**Result:** One completed KVM run on `Linux (none) 7.1.8 #10 SMP PREEMPT Tue
Oct 6 18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Source command address | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| Pointer | 31 | 623,462 | 17,461 | 759 | 43 |
| Unmasked ordinal | 31 | 623,470 | 17,461 | 759 | 43 |
| Pointer | 32 | 699,314 | 20,308 | 713 | 50 |
| Unmasked ordinal | 32 | 701,573 | 20,124 | 730 | 48 |
| Pointer | 33 | 699,314 | 20,308 | 713 | 50 |
| Unmasked ordinal | 33 | 701,573 | 20,124 | 730 | 48 |

The limit remains 1,000,000 processed instructions, with `mark_read=0`.
[Paired deltas](proof-delta.csv) show ordinal source adds eight processed
instructions at 31 with unchanged state counts. At 32/33 it adds 2,259
processed instructions, reduces total states by 184 and maximum states per
instruction by two, and increases peak states by 17. Bounds 32 and 33 have
identical statistics within each form; pointer controls reproduce the preceding
run. Successful logs contain only 178-byte final statistics, without detailed
states that could explain the differing exploration.

All [3,168 BPF checks](checks.csv) and [3,168 native checks](native-checks.csv)
match the [4,096-case independent oracle](oracle.csv). Counts zero and one
each include 96 BPF and 96 native checks. See [execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv) and [commands](walks.csv).

| Generated code | Pointer source | Unmasked ordinal source |
|---|---:|---:|
| Entry ELF bytes | 1,224 | 1,240 |
| Entry BPF slots / instructions | 153 / 146 | 155 / 148 |
| Entry conditional branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots including shared bodies | 745 | 747 |
| Loaded program JIT bytes | 4,271 | 4,276 |
| Entry JIT bytes | 727 | 732 |
| Compiler-reported entry frame bytes | 16 | 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 657 / 27 / 24 | 657 / 27 / 24 |

See [ELF](elf.csv), [functions](functions.csv), [JIT entries](jit-entries.csv),
[stack](stack.csv) and [native functions](native-functions.csv). Eight recurrence
bodies remain shared with zero-byte BPF frames. Both entries keep three
eight-target dispatches ordered 1,5,3,7,0,4,2,6. There remains one selected
recurrence call per executed visit; static call sites do not count those calls.
Equal native sizes do not establish byte identity or equal runtime cost.

[Saved code](loop-code.csv) shows pointer PHIs for pointer source and i64
ordinal PHIs plus indexed array addresses for ordinal source in optimized IR.
Code generation turns the unmasked ordinal into a map pointer carried in
`r9`, advanced by two at slot 64. It points one byte ahead of the current
command: group loads use offsets -1/0 at slots 109/147. Pointer source advances
`r9` by two at slot 62 and loads offsets 0/1 at slots 107/145. The ordinal's
setup adds the map base and `0x1801` after selecting ordinal zero/one;
pointer source selects the two initial addresses directly. Both retain
64-bit group countdowns in `r8` and spills at -8/-16. Initialization, pointer
bias and layout change together; the statistics do not isolate a verifier
mechanism. The stock verifier accepts both pointer representations here.

Within each source form, versus bound 32 only guard bytes 76/84 differ and
relocation layout agrees. Between forms, [unlinked text and relocation
positions differ](code.csv), with 31 relocation records apiece. Comparisons
are read-only inspection of ordinary compiler output, not bytecode rewriting
or claims of loaded/JIT byte identity. [IR](ir.csv) has three switches/five
conditional branches per entry, without likelihood metadata or
[frontend probability calls](frontend.csv).

**What it teaches:** An unmasked wide ordinal can become advancing-pointer
BPF without explicit pointer source. It retains a different pointer bias and
initialization, costing two slots and five JIT bytes here. Frame size agrees,
while verifier state totals and peaks can move in different directions at
equal source visit counts. This bounded result supplies no speedup, generic
mask-removal rule, Linux equivalence or WK gain. A next small question is
whether an unmasked 32-bit ordinal keeps this pointer progress or restores
per-visit address arithmetic.

**Data/raw:** `results/proto-bpf-loop-paired-unmasked-ordinal-20261010/`.
This analysis cites the one run; adjacent CSVs retain its key data, together
below 1 MB. Sources, compiler output, KVM output, full stock logs, public
dumps and generated work are compressed. Compressed raw remains; byte-exact
archived uncompressed work retires only after analysis and extracts are
pushed. No canonical IR/BTF/image copy, kernel/product edit, bytecode rewriting
or whole-image batch. WK's guest helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/run.py --out results/proto-bpf-loop-paired-unmasked-ordinal-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/extract.py --out results/proto-bpf-loop-paired-unmasked-ordinal-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal
python3 experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal/inspect-loops.py --out results/proto-bpf-loop-paired-unmasked-ordinal-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-unmasked-ordinal
```
