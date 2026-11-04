# Explicit command pointer under Linux overflow flags

**Question:** Does an explicit pointer reduce loop text and stock verification
work versus the wide signed ordinal while keeping `-fno-strict-overflow`?
[The preceding control](../bpf-loop-paired-kernel-ordinal-width/README.md) recovered
pointer progress from a 64-bit ordinal.

**Setup:** Six entries at bounds 31/32/33 change command representation, initial
value, read and helper parameter: signed long unmasked ordinal (`o31/o32/o33`)
versus volatile byte pointer (`p31/p32/p33`). They keep odd-first paired countdown
visits, a 64-bit count masked by 255, zero/above-bound returns, shared recurrence
bodies and the C++ libbpf harness. Positions 0–32/final progress at most 33 stay
inside the 256-byte command array. BPF and separate native entries retain the
kernel overflow flag. This bounded fixture tests one option, not full Kbuild.

Clang 18.1.3/LLVM 18 BPF v3, `-O2 -g -fno-jump-tables`, unrolling disabled.
One one-vCPU, 4-GiB KVM guest boots the canonical image in place with unchanged
stock verifier/JIT/budgets. Valid counts run four command patterns, recurrence
counts 0/112 and dominant targets 0/7; an independent single-step oracle covers
0–255. Above-bound returns are not executed. BPF cases restore a map, attach
raw `sys_enter`, call `getpid`, detach and compare sum, final observed value and
unchanged inputs/count/commands. Snapshots do not prove intermediate writes,
faults, concurrency or Linux behavior. Untimed; no re-entry cost measured.

**Result:** Guest: `Linux (none) 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC
2026 x86_64`. All six [stock loads](admission.csv) admit:

| Representation | Bound | Processed instructions | Total states | Peak states | Max states/instruction |
|---|---:|---:|---:|---:|---:|
| ordinal | 31 | 623,470 | 17,461 | 759 | 43 |
| pointer | 31 | 623,462 | 17,461 | 759 | 43 |
| ordinal | 32 | 701,573 | 20,124 | 730 | 48 |
| pointer | 32 | 699,314 | 20,308 | 713 | 50 |
| ordinal | 33 | 701,573 | 20,124 | 730 | 48 |
| pointer | 33 | 699,314 | 20,308 | 713 | 50 |

Limit: 1,000,000; `mark_read=0`. [Pointer minus ordinal](proof-delta.csv) saves
eight processed instructions at 31 and 2,259 at 32/33. At 32/33 total states
rise by 184, peaks fall by 17 and maximum states/instruction rise by two.
Successful logs have 178-byte statistics only, no pruning explanation.
All [3,168 BPF](checks.csv) and [3,168 native](native-checks.csv) checks match
the [4,096-case oracle](oracle.csv); zero/one each have 96 checks per backend.
[Execution](execution.csv), [inputs](inputs.csv), [permutations](permutations.csv)
and [commands](walks.csv) retain coverage.

| Generated code | ordinal | pointer |
|---|---:|---:|
| Entry ELF bytes / BPF slots / instructions | 1,240 / 155 / 148 | 1,224 / 153 / 146 |
| Loaded slots / JIT bytes | 747 / 4,276 | 745 / 4,271 |
| Entry JIT bytes / frame bytes | 732 / 16 | 727 / 16 |
| Static stack loads / stores | 2 / 2 | 2 / 2 |
| Native entry bytes | 657 | 657 |

[ELF](elf.csv), [functions](functions.csv), [JIT](jit-entries.csv), [stack](stack.csv)
and [native text](native-functions.csv): shared bodies keep zero-byte frames;
both entries retain 29 BPF/JIT branches and 24 direct call sites, native 27/24.

[Loop code](loop-code.csv) keeps integer versus pointer PHIs. Both emitted loops
advance map pointers by two and retain 64-bit countdowns/spills at -8/-16.
The ordinal's pointer is one byte ahead with loads -1/0; explicit loads use 0/1.
Initialization/layout also differ; no single LLVM pass or verifier cause is
isolated. Within each form only guard bytes 76/84 differ versus bound 32;
[between forms text/relocation positions differ](code.csv). Ordinal unlinked
text/all relocations match the preceding wide entries; pointer matches the
[earlier default-flags pointer](../bpf-loop-paired-command-pointer/README.md).
Corresponding verifier counters reproduce; no loaded/JIT byte-identity claim.
[IR](ir.csv)/[frontend](frontend.csv) retain unchanged dispatch structure.

[Annotation counts](annotation-scope.csv) correct the preceding report's broad
absence claim: both have zero `inbounds` GEP instructions, but fixed-address
constant operands remain. Ordinal: five runtime occurrences; pointer: seven
runtime plus two debug occurrences. Six preceding width entries have five
runtime occurrences each. Counts describe textual uses, not unique expressions.
This host report correction changes no executable output.

**What it teaches:** Explicit progress saves two BPF slots/five JIT bytes and
a little processed work, without saving frames or native text. Less work can
coexist with more states. No generic Linux rewrite, speedup or WK gain.
Next: at bounds 34/35/36, which form first reaches the stock processed limit?

**Data/raw:** `results/proto-bpf-loop-paired-kernel-command-pointer-20261010/`.
This analysis and adjacent CSVs (together below 1 MB) cover one KVM run and the
host correction. Historical comparisons cite
`results/proto-bpf-loop-paired-kernel-ordinal-width-20261010/` and
`results/proto-bpf-loop-paired-command-pointer-20261010/`, analyzed in linked reports.
Compressed source, compiler/KVM output, stock logs, public dumps and work remain,
including `kernel-overflow-flags.txt.gz` and initial-counts JSON/parser. Byte-exact
archived uncompressed work retires after analysis/extracts are pushed. No
canonical IR/BTF/image copy, kernel/product edit, bytecode rewrite or whole-image
batch; WK's helper transports this fixture only.

```sh
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/run.py --out results/proto-bpf-loop-paired-kernel-command-pointer-NEW
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/extract.py --out results/proto-bpf-loop-paired-kernel-command-pointer-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer
python3 experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer/inspect-loops.py --out results/proto-bpf-loop-paired-kernel-command-pointer-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-paired-kernel-command-pointer
```
The last command also needs both retained historical raw paths.
