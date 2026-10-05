# Memory bit-test instruction lifting (2026-10-05)

## Compiler change

The C++ lifter binds memory and index operands through LLVM's constraint
parser, expands operand references, and records instructions from LLVM's X86
MC assembler parser. BT32mr, BT32mi8, BT64mr and BT64mi8 now lower to a load,
shift and carry result. The exact-template `bit_test` read rule is removed;
atomic BTS/BTR updates retain their existing lowering.

Register indices address a signed bit-string offset, including preceding
words. Immediate indices mask to the low five/six bits in the same word.
Opcode width controls operand truncation and the load. Loads allow unaligned
addresses, preserve asm volatility, and preserve compiler memory clobbers.
Only the defined carry output is accepted. Extra instructions, raw byte/value
emissions, section switches and segmented operands remain untouched.

The ready table's sole legacy read form, including its whitespace,
constraints, byte result and sideeffect flag, remains a native fixture.
Eight fixtures perform **800,000 native original-asm versus lifted-IR
comparisons**, covering all four opcodes, negative offsets, unaligned loads,
immediate masking, register-width modifiers and literal indices. Eight
negative fixtures cover unsupported flags, segments, instruction bundles,
metadata/data directives and noncanonical flag result types. LLVM verification,
BPF emission and the frozen producer with an empty template table pass.
An attempted wider flag-result fixture fails in LLVM's native backend with
`Glue output operand is of invalid type`; that diagnostic is retained and
those forms are rejected.

## Paired cohort

The measurement starts from P's `6032268b` iterator-range replay of R's
completed dd9ff round: **1,009 cut roots**, same image, final native identities
and producer recipe. Only the lifter changes; the proven numeric-iterator
range fix remains enabled. LLVM/Clang **18.1.3**, frozen compiler **eb543980**,
kernel source **dd9ff6c42**, guest image SHA-256
`5fada650ffdca2a0f11a007312e7f18c3365212126284178140e33560daca2c8`.

The C++ source census finds **55 BT64mr sites across 39 roots**. These include
private helpers in cut units. All 39 affected roots are rebuilt; previously
21 compiled and 18 stopped in codegen, with no stock admissions in that group.
The census also retains three existing `Invalid no_cfi record` reader failures;
11 cohort roots have no extracted unit. Neither is treated as a lifted root.

| Metric | Before | After | Observed change |
| --- | ---: | ---: | ---: |
| Compiled | 761 | 761 | 0 |
| Stock admitted | 19 | 19 | 0 |
| Bound together | 19 | 19 | 0 |
| Clean running | 17 | 16 | -1 |

All previous admissions remain admitted. **740/761 objects are byte-identical**;
the 21 changed objects are rejected, including all rebuilt compiled roots.
Every admitted object is byte-identical. The three changed stock diagnostics
are `set_task_cpu` (now stops earlier at a cpumask variable-offset access,
before the native trace-import permission failure), `ttwu_queue_wakelist`
(register renumbering at the same cpumask rejection) and `do_dup2`
(instruction renumbering at the same terminal atomic update). No root is
unblocked through compilation or admission by this landing.

All 19 admitted objects reload and bind together. The workload exercises 17,
with **3,096 compiled calls / 17 existing sigaction fallbacks**, equal BusyBox
stdout and divergence -1. `kernfs_active`, previously exercised, is uncalled
in this run; its object is unchanged. It and `tracefs_d_revalidate` are excluded
from clean running, alongside the existing sigaction fallback root. Thus the
observed running count decreases by one with coverage, without losing an
admission. `reusable_anon_vma` retains 14 compiled calls / zero fallback.
Both four-vCPU / 3 GiB KVM guests exit zero; console recovery is empty.

R published a newer completed round during this paired measurement:
**791 compiled / 21 admitted / 18 clean running over 1,062 roots**
(`9b5306aa`, `runtime/NATIVE-COHORT.md`,
`results/r-unified-array-20261005.tar.gz`). Its source/native metadata,
authority and recipe differ. This patch is not measured on that newer pin;
it becomes the next baseline rather than an attributed gain here.


## Opcode residue

The following C++ MC diagnostic examines the source bodies of the **53**
roots whose recorded first codegen failure is `invalid register/token name`.
It removes calls handled by the MC frontdoor, then binds and parses remaining
source instructions. It runs before section, architectural and template
lowerings: these are remaining MC-frontdoor occurrences, not counts of sole
blockers or predictions of admissions. A site can contribute multiple opcodes;
root counts overlap. `UNBOUND` records missing diagnostic bindings/parses and
is not an opcode. CLI/STI and architectural scopes remain Q work; section and
exception bundles remain U work.

| MC opcode | Occurrences | Affected roots |
| --- | ---: | ---: |
| UNBOUND | 148 | 35 |
| CLI | 38 | 35 |
| STI | 36 | 27 |
| MOV32mr | 28 | 14 |
| POP64r | 27 | 24 |
| PUSHF64 | 27 | 24 |
| CALL64pcrel32 | 23 | 10 |
| ADD32mi8 | 12 | 6 |
| TRAP | 6 | 4 |
| PAUSE | 4 | 4 |
| CMPXCHG32rm | 2 | 1 |
| MOV64mr | 2 | 2 |
| BTS64mi8 | 2 | 1 |
| RDFSBASE64 | 1 | 1 |
| AND32mr | 1 | 1 |
| FNINIT | 1 | 1 |
| LDMXCSR | 1 | 1 |
| JCC_1 | 1 | 1 |
| LAR32rr | 1 | 1 |
| XOR32rr | 1 | 1 |

## Remaining work and evidence

No general nested/loaded-pointer resumable-state support is added here.
The three tree walks and `hrtimer_active` still need typed persistent state;
source iteration semantics and stock verifier limits are unchanged.

Raw: **`results/p-loop-next-20261005.tar.gz`** contains the producer patch and
recipe, census and MC diagnostic sources, native comparisons, all affected
build results, full stock loads, the composed guest and verdict comparison.
Large IR/images remain outside results. Completed P guest/function outputs
and the superseded object archive are retired after compression. Removed
product Python generators are neither restored nor called.
