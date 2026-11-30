# Outlining volatile steps shrinks code with different proof costs

**Question:** Does a shared noinline volatile step recover code size, and
what verifier work and call structure does it add?

**Setup:** Eight programs: inline/noinline step × ascending caller masks
`[65,67,71,79,87,95,111,127]` or reversed masks × static/global linkage.
Both the recurrence and retained step use the selected linkage. Every step
performs unsigned `x = x * 1664525 + 1013904223`, then a volatile 64-bit
write to `data.observed` at offset 32 in a 40-byte map value. Count is
`n & 127`, grouped into sixteen steps with 8/4/2/1 remainder handling.
Recurrence arguments are 64-bit; the countdown is 32-bit. The recurrence
is noinline, loop unrolling disabled. These bounds are toy semantics.

LLVM 18.1.3/O2/BPF v3, ordinary BTF; unchanged stock Linux 7.1.8 #10
in one-vCPU/4-GiB KVM. A C++ loader uses libbpf's C API, attaches to raw
`sys_enter`, invokes getpid and compares against a native single-step
fixture with the same volatile writes. Identical inputs cover small and
large complementary counts/selectors, eight selectors and four seeds.
The inline control repeats the sixteen-step case from
[the preceding prototype](../loop-volatile-grouping/analysis.md).

**Result:** All eight loaded and matched **65,536 native comparisons**
(8,192 each): result, final `observed` and unchanged input fields.
Each case includes 552 zero counts retaining the all-ones field sentinel,
4,096 counts above 63, reaches 127 and covers all sixteen remainders and
all eight main group counts. Summed native step counts are 359,424 per
case; this is input/oracle accounting, not a measured dynamic event count.

| Linkage / caller masks | Processed instructions, inline → outlined | Total / peak states | Maximum states/instruction |
|---|---:|---|---:|
| Static / ascending | 1,108 → 2,306 | 28/26 → 227/224 | 4 → 7 |
| Static / descending | 899 → 1,831 | 21/20 → 135/135 | 4 → 7 |
| Global / either | 519 → 409 | 14/14 → 45/45 | 3 → 1 |

Static processed work grows **104–108%**; global processed work falls
**21.2%**, while total/peak states grow in every pair. No stock limit is
reached (processed limit 1,000,000). Saved level-one logs are 101–104 bytes
for static cases, 169 bytes for inline globals and 163 for outlined globals.
The latter name only `step` as safe: successful global checks reset earlier
level-one log text. This is whole-load success, not a per-function named
admission inventory; see [the attribution lesson](../../../../../archive/lessons/global-verification-attribution.md).
`rc=0` establishes success despite stale saved errno 22.

Recurrence code shrinks **123→83 BPF slots**, with a **seven-slot** shared
step. Combined helper slots shrink **123→90** (26.8%); emitted/translated
program slots **185→152** (17.8%). JIT text shrinks **993→727 bytes** (26.8%).
The entry stays at 62 slots and has one recurrence call. Inline IR/BPF have
31 volatile store sites in the recurrence. Outlined IR/BPF retain **31 step
call sites**, zero recurrence stores and one store in the shared step.
All loaded function sizes match the named emitted functions.

The outlined step executes a move, multiply, add, map-address load, store
and return (six instructions; the address load occupies two slots).
Each recurrence call site adds an argument move. Count/remainder state
occupies preserved registers `r6/r7`. The main backward loop remains:
inline continuing iterations have 51 instructions; outlined iterations
have 35 recurrence instructions plus sixteen executions of the helper.
This code-structure accounting is not a cycle or retired-instruction
measurement. It exposes per-step direct calls and map loads instead of
the inline loop's shared map load. Cycles and verification time unmeasured.

Entry bytes match across outlining and linkage before relocation.
Outlined static/global helper bytes differ: static ELF places recurrence
before step and resolves local calls; global ELF places step first and
uses symbol relocations. Loaded BTF function offsets are `[0,62]` inline
and `[0,62,145]` outlined, with recurrence at 62 and step at 145 for either
linkage. The CSV preserves these layouts and actual public call fields.

The initial audit incorrectly treated dump call immediates as relative
offsets and stopped after the complete KVM evidence was saved. The stock
dump puts the subprogram ID in `imm` and the short relative offset in `off`.
Correcting the reader against stock `prepare_dump_pseudo_call` recovers
the call targets; all relative offsets also agree here. No loaded object,
kernel or verifier budget changed, and no second execution was needed.
Initial/final readers and the correction are retained in compressed raw.
[Dump lesson](../../../../../archive/lessons/px2-public-call-dump.md).

**What it teaches:** Sharing effectful code saves text without removing
the effects. Static caller-context verification pays substantially more
proof work here; global prototype-based verification pays fewer processed
instructions but more states. Code size, processed work, state counts and
runtime call costs need separate evidence.
[Outlining lesson](../../../../../archive/lessons/px2-loop-volatile-outlining.md).
Final values and emitted store sites do not establish complete store
sequences, faults, concurrent observers or Linux/WK admission gains.

**Data/raw:** [results.csv](results.csv), eight rows/5,986 bytes, records
verdicts, sizes, proof counts, stores/calls, loaded function/call layout,
comparison and count coverage.
[results/proto-loop-volatile-outlining-20261010/](../../../../../results/proto-loop-volatile-outlining-20261010):
~6.0 MiB compressed sources, commands, IR, objects/disassembly, KVM
serial/archive, verifier logs, translated BPF, comparisons and audit.
Build originals remain until the analysis/CSV and lessons are pushed;
compressed evidence remains thereafter. Canonical inputs read in place;
no whole-image run and no product changes.

Reproduce with a fresh output path from the repository root:

```sh
python3 experiments/proto/archive/loops/loop-volatile-outlining/run.py --out results/proto-loop-volatile-outlining-NEW
python3 experiments/proto/archive/loops/loop-volatile-outlining/extract.py --out results/proto-loop-volatile-outlining-NEW --csv experiments/proto/archive/loops/loop-volatile-outlining/results.csv
```

**Next:** Does outlining a whole sixteen-step group reduce call frequency
while retaining the code-size and global proof-work benefit?
