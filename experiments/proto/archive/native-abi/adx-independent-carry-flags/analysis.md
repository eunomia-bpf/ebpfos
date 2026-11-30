# Independent carry state in ADCX and ADOX

**Question.** Do ADCX and ADOX preserve independent carry state when their
order changes, and can a compiler treat their flags like ordinary addition?

**Setup.** A native module executes one ADCX and one ADOX on distinct
destination/source registers, at 32 or 64 bits, in both orders. Four seeds
(`0x40`, `0x95`, `0x894`, `0x8d5`) supply every incoming CF/OF combination
and varying SF/ZF/AF/PF. ADD/SAHF seed the flags. PUSH/POP capture the
arithmetic bits before, between and after the instructions without changing
them. Disassembly retains all four order/width forms and both opcodes.

Eight ADCX input pairs are `(0,0)`, `(0,mask)`, `(mask,0)`, `(mask,1)`,
`(sign-1,1)`, `(sign,sign)`, `(mask,mask)` and `(sign,mask)`, where
`mask=2^width-1` and `sign=2^(width-1)`. ADOX uses the pair three slots
later modulo eight. Distinct upper patterns expose 32-bit writeback and
unchanged full source registers. A CPU-1-bound worker runs every case in a
preemption-disabled task and a pinned 500-microsecond hard timer. Native C
checks both full results, every defined/preserved arithmetic flag, sources
and context. Independent Python uses unbounded sums and signed range tests,
then compares the retained cases across orders.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12, ADX and SAHF support. This is native execution;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 256 cases / 128 actual hard timers,
executing 512 studied instructions. All result, flag, source and context
checks pass. All 128 paired order comparisons agree in both complete
destinations, both unchanged full sources and final arithmetic flags.

| Instruction | Incoming carry | Outgoing unsigned carry | Other arithmetic flags |
|---|---|---|---|
| ADCX | CF | CF | OF/SF/ZF/AF/PF preserved |
| ADOX | OF | OF | CF/SF/ZF/AF/PF preserved |

Every intermediate flag capture matches the update of only the first
instruction's selected bit; the second retains it while updating its own.
ADOX's outgoing OF differs from signed overflow in 144 of 256 cases. For
example, `mask+1+OF` returns 0 or 1 with OF=1 but no signed overflow;
`(sign-1)+1` with incoming OF=0 returns sign with OF=0 despite signed
overflow. The signed comparison is an independent calculation on executed
inputs, not a separate ordinary-ADC execution.

SF/ZF/AF/PF remain equal to their seeds in all middle/final captures. In 64
cases, final ZF is still 1 while both results are nonzero. A flag value is
therefore not necessarily a predicate of these instructions' result. All
128 width-32 cases clear both upper destination halves, while source upper
bits remain unchanged; width-64 cases produce the full modular sum.

All calls remain on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1. Timer counts are 65,537
(73 cases) or 65,538 (55); every timer has `in_hardirq()`=65,536 and IRQs
disabled. Elapsed median is 40 ns for both orders in both contexts, including
clocks, dispatch, seed and three flag captures around the two additions.
These timings are not instruction cycles or a native/BPF comparison. The
180 ns maximum remains in the CSV. Timer-wait median is 528,165 ns
(512,380–3,309,260), including the programmed 500,000 ns.

One `clocksource: Watchdog remote CPU 1 read timed out` notice precedes
setup and remains in the CSV; its cause was not traced. There are no build
warnings, guest BUG/WARNING, timeouts or extraction errors. The original
guest archive passes its gzip checksum. Independent analysis recomputes
all 512 instruction results and middle/final flags, checks all 128 paired
orders, and matches all 258 raw semantic records field-for-field.

**What it teaches.** Faithful assembly lifting needs separate CF and OF
state with an instruction-specific write mask. ADOX uses OF for unsigned
carry; treating it as signed overflow changes the following carry input.
Recomputing untouched flags from the new result also changes behavior.
The documented [ADCX contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=131)
and [ADOX contract](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=150)
describe the separate bit updates. Memory/aliased operands, repeated
multiword carry chains, flag-consuming branches, other processors and
compiled replacements remain unmeasured.

**Evidence.** This README analyzes
`results/px3-adx-independent-carry-flags-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original guest archive,
commands, configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 261 data rows, 79,736 bytes.
[Lesson](../../../../../archive/lessons/adx-carry-bits-have-independent-write-masks.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/adx-independent-carry-flags/run.py \
  --out results/px3-adx-independent-carry-flags-<new-run>
python3 experiments/proto/archive/native-abi/adx-independent-carry-flags/analyze.py \
  --out results/px3-adx-independent-carry-flags-<new-run>
```
