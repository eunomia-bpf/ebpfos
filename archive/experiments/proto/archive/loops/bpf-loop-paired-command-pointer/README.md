# Advancing command pointers in an odd-first paired loop

**Question:** Does advancing a command pointer instead of rebuilding masked
ordinal addresses reduce stock verification work or frame size? The
[preceding prototype](../bpf-loop-paired-ordinal-width/README.md) found that
widening the ordinal left the 16-byte frame and reported state totals unchanged.

**Setup:** Six C entries at bounds 31/32/33 capture `unsigned long records =
data.records & 255`, return zero for zero or above-bound counts, perform an
odd first visit when needed, then count down `records >> 1` two-visit groups.
Controls use unsigned 32-bit ordinals and `data.commands[ordinal & 255]`.
Pairs initialize a volatile byte pointer at `data.commands`, load through it
and advance after each visit. Counts up to 33 never wrap the command index:
reads cover positions 0 through count minus one, and even the final pointer
advance remains within the 256-byte array. Both forms preserve source visit
order, command reads and recurrence writes. Cursor arithmetic remains 32-bit
and circular; count and group countdown remain 64-bit. The fixture guard is
no proposed cap on Linux work.

Clang 18.1.3/LLVM 18 BPF v3 `-O2 -g`, entries `-fno-jump-tables`, unrolling
disabled. The visit helper always inlines; eight shared recurrence bodies
compile once and retain volatile writes. A C++ harness uses the libbpf C API.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place with unchanged
stock verifier, JIT and budgets. Each entry loads once. Native variants run
separately in the same guest, untimed. Every valid count runs forward,
backward, alternating and pseudorandom commands, recurrence counts 0/112,
and dominant targets 0/7. Actual inputs, permutations and commands are saved.
An independent single-step recurrence oracle uses a signed circular position
and emits all counts 0–255. Above-bound returns are not executed.

Each admitted BPF case restores the map, attaches raw `sys_enter`, calls
`getpid`, detaches and checks sum, final observed value and unchanged inputs,
count and commands. Extraction checks exact case coverage, empty sentinels
and oracle periodicity. Final snapshots do not prove every intermediate
volatile write, fault, concurrent mutation or Linux behavior.

**Result:** One completed KVM run on `Linux (none) 7.1.8 #10 SMP PREEMPT Tue
Oct 6 18:08:32 UTC 2026 x86_64`. All six [stock loads](admission.csv) admit:

| Command address | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| Masked ordinal | 31 | 657,781 | 17,185 | 697 | 45 |
| Advancing pointer | 31 | 623,462 | 17,461 | 759 | 43 |
| Masked ordinal | 32 | 805,239 | 20,675 | 681 | 48 |
| Advancing pointer | 32 | 699,314 | 20,308 | 713 | 50 |
| Masked ordinal | 33 | 805,239 | 20,675 | 681 | 48 |
| Advancing pointer | 33 | 699,314 | 20,308 | 713 | 50 |

The limit remains 1,000,000 processed instructions, with `mark_read=0`.
[Paired deltas](proof-delta.csv) show pointer progress saves 34,319 processed
instructions at bound 31 and 105,925 at 32/33. Total states increase by 276
at 31 and fall by 367 at 32/33; peak states increase by 62/32 respectively.
Maximum states per instruction fall by two at 31 and rise by two at 32/33.
Bounds 32 and 33 have identical statistics within each form. Controls
reproduce the preceding run. All successful logs contain only 178-byte
final statistics, without detailed states or an explanation of pruning.

All [3,168 BPF checks](checks.csv) and [3,168 native checks](native-checks.csv)
match the [4,096-case independent oracle](oracle.csv). Counts zero and one
each include 96 BPF and 96 native checks. See [execution](execution.csv),
[inputs](inputs.csv), [permutations](permutations.csv) and [commands](walks.csv).
No cycles or re-entry costs were measured.

| Generated code | Masked ordinal | Advancing pointer |
|---|---:|---:|
| Entry ELF bytes | 1,296 | 1,224 |
| Entry BPF slots / instructions | 162 / 154 | 153 / 146 |
| Entry conditional branches / direct call sites | 29 / 24 | 29 / 24 |
| Loaded program slots including shared bodies | 754 | 745 |
| Loaded program JIT bytes | 4,309 | 4,271 |
| Entry JIT bytes | 765 | 727 |
| Compiler-reported entry frame bytes | 16 | 16 |
| Static BPF stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes / branches / direct call sites | 641 / 27 / 24 | 657 / 27 / 24 |

See [ELF](elf.csv), [functions](functions.csv), [JIT entries](jit-entries.csv),
[stack](stack.csv) and [native functions](native-functions.csv). The eight
recurrence bodies remain shared and have zero-byte BPF frames. Both entries
retain three eight-target dispatches ordered 1,5,3,7,0,4,2,6. Static call sites
do not count executed calls: each visit still makes one selected call.

[Saved loop code](loop-code.csv) shows pointer PHIs in optimized IR, rather
than the control's i32 ordinal PHIs and command-index masks. BPF carries the
map pointer in `r9`, loads group commands directly at offsets 0/1 (slots
107/145) and advances it by two (slot 62). Odd initialization chooses command
position 0/1 before the group loop. The control rebuilds masked addresses at
slots 105/106 and 148/149/150. Group countdown remains 64-bit in `r8` and
spill locations remain -8/-16. Pointer initialization, address operations,
sum/cursor instruction order and layout change together; final counters do
not isolate one verifier mechanism. [IR](ir.csv) has three switches/five
conditional branches per entry, with no likelihood metadata or
[frontend probability calls](frontend.csv).

Within each address form, text and relocations share layout across bounds;
versus bound 32 only guard bytes 76/84 differ. Between forms, text sizes and
relocation positions differ: pointer entries have 31 relocation records
versus 32 for controls. [Comparisons](code.csv) inspect ordinary compiler
output without rewriting it or asserting loaded/JIT byte identity.

**What it teaches:** Explicit pointer progress removes address masks and
shrinks BPF/JIT text, but retains the two spills and 16-byte frame. It reduces
processed verification work here while increasing peak states; total states
move differently at different bounds. Native text grows despite smaller BPF
text. The bounded fixture supplies no speedup, generic Linux lowering or WK
admission gain. A next small question is whether an unmasked 64-bit ordinal
produces the same advancing-pointer code without explicit pointer source.

**Data/raw:** `results/proto-bpf-loop-paired-command-pointer-20261010/`.
This analysis cites the one run; adjacent CSVs retain its key data, together
below 1 MB. Sources, compiler output, KVM output, full stock logs, public
code dumps and generated work are compressed. Compressed raw remains;
byte-exact archived uncompressed work retires only after the analysis and
extracts are pushed. No canonical IR/BTF/image copy, product/kernel edit,
bytecode rewriting or whole-image batch. WK's guest helper transports only
this fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-command-pointer/run.py --out results/proto-bpf-loop-paired-command-pointer-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-command-pointer/extract.py --out results/proto-bpf-loop-paired-command-pointer-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-command-pointer
python3 experiments/proto/archive/loops/bpf-loop-paired-command-pointer/inspect-loops.py --out results/proto-bpf-loop-paired-command-pointer-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-command-pointer
```
