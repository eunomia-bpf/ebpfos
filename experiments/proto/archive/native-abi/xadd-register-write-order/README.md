# XADD's sum wins when both outputs name the same register field

**Question.** Can register XADD be replaced by saving the old destination,
adding the source to the destination, then copying the saved value to the
source? What changes when the two operands are the same field or the low
and high bytes of one register?

**Setup.** A native module executes XADD and that actual MOV/ADD/MOV
expansion, each with fresh inputs and a six-flag seed (`0x895` or `0x40`).
Forms 0/1 use separate registers or the same register at 8/16/32/64 bits.
Forms 2/3 use BH→BL or BL→BH at 8 bits. RBX holds the tested destination;
RAX seeds flags and then saves the old destination in the expansion. The
separate source remains an ordinary register operand. Disassembly retains
ten XADD forms and ten corresponding three-instruction sequences; high-byte
forms use legacy encodings without a REX prefix.

Ten low-width destination/source pairs are `(0,0)`, `(0,1)`, `(1,0)`,
`(15,1)`, `(sign-1,1)`, `(sign,sign)`, `(mask,1)`, `(mask,mask)`, `(0x55,0xaa)`
and `(0xaa,0x55)`. Same-field forms use the destination as both operands;
the separate source register is unused and checked unchanged. Byte-pair
forms place the two inputs into BL/BH. All narrow registers start with
nonzero upper bits. Every input runs on CPU 1 in a preemption-disabled task
and from a pinned 500-microsecond hard timer. Native C checks full registers,
six flags and context. Independent Python reads original field values,
computes signed/unsigned addition and applies the two opposing write orders.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF. No LLVM replacement, BPF compilation,
verifier admission or BPF JIT ran. No memory operand or LOCK prefix is tested.

**Result.** One guest completes 400 comparisons, 800 executed sequences
and 200 actual hard timers. All independently predicted full values, six
flags, context and timeout checks pass; equivalence fails as follows.

| Operand relationship | Comparisons | Different full-register results |
|---|---:|---:|
| Separate registers | 160 | 0 |
| Same register field | 160 | 128 |
| BH source, BL destination | 40 | 0 |
| BL source, BH destination | 40 | 0 |

Native same-field XADD leaves the doubled value. The expansion writes that
sum and then overwrites it with the old destination. For the 32 zero-input
same-field cases those values coincide; the other 128 differ. For example,
64-bit input 1 produces 2 with XADD and 1 with the expansion. With the sign
bit as input, XADD produces zero while the expansion restores the sign bit.
Both sequences still report the addition's flags. All 800 six-flag results
match, including 88 signed-overflow comparisons. In 16 same-field comparisons,
the expansion's final destination is nonzero while its ZF remains set.

The 160 executed byte-pair sequences retain the correct sum byte and the
original destination byte in their two separate fields. For old BL=1 and
BH=0, BH→BL produces low word `0x0101`, while BL→BH produces `0x0100`.
Bits above the low word and the unused separate source remain unchanged.
All 240 observed 32-bit output writes zero-extend; all 80 unused separate
source observations at 32 bits retain their complete input. Low-byte/word
forms preserve the appropriate upper bits.

Every comparison stays on CPU 1 with page-fault count zero and matching
before/after context. Task preempt count is 1. Every timer has
`in_hardirq()`=65,536 and IRQs disabled; preempt counts are 65,537 (105
comparisons) or 65,538 (95). Elapsed medians, in ns:

| Form | Task XADD / expansion | Timer XADD / expansion |
|---|---:|---:|
| Separate registers | 40 / 40 | 50 / 40 |
| Same register field | 40 / 40 | 50 / 40 |
| BH→BL | 40 / 30 | 40 / 30 |
| BL→BH | 40 / 40 | 50 / 40 |

These include clocks, dispatch, flag seeding/capture and stores, not
instruction cycles or a native/BPF comparison. The unexplained 23,280 ns
timer same-field-XADD maximum remains in the CSV; its cause was not traced.
Timer-wait median is 527,450 ns (519,500–567,740), including the programmed
500,000 ns. No build warnings, guest BUG/WARNING, watchdog notices,
timeouts or extraction errors occur. All 1,202 raw semantic records match
the joined CSV; maximum message length is 373 characters. Original archive
and all compressed outputs pass gzip checksums. Independent analysis checks
1,600 full-register observations and 800 six-flag results.

**What it teaches.** Matching arithmetic flags does not establish matching
register results. A compiler must read the original operands, compute both
outputs, and give the sum write priority when outputs name the same field.
For two bytes of one register, it must retain both field writes and the
untouched bits. This agrees with the documented [XADD output order](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=25).
Other processors, memory atomicity and compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-xadd-register-write-order-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console/original archive, commands,
configuration/compiler facts and independent audit.
[Adjacent CSV](measurements.csv): 404 data rows, 125,983 bytes.
[Lesson](../../../../../archive/lessons/xadd-sum-write-wins-over-old-value-output.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/xadd-register-write-order/run.py --out results/px3-xadd-register-write-order-<new-run>
python3 experiments/proto/archive/native-abi/xadd-register-write-order/analyze.py --out results/px3-xadd-register-write-order-<new-run>
```
