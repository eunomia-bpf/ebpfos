# Equal low products do not imply equal high halves or overflow

**Question.** Can MUL and one-operand IMUL share a low-product result and
the same high-half/overflow rule? Which implicit registers do they write?

**Setup.** A native module executes register-source MUL/IMUL at
8/16/32/64 bits. Ten raw operand pairs are `(0,mask)`, `(mask,1)`,
`(mask,mask)`, `(sign,1)`, `(sign,2)`, `(sign-1,2)`, `(3,5)`,
`(sign-1,sign-1)`, `(1,mask)` and `(mask,2)`, where `mask=2^width-1`
and `sign=2^(width-1)`. The multiplicand occupies AL/AX/EAX/RAX; source
upper bits are distinct. RAX's unused bits and the complete RDX start
with nonzero patterns. Two seeds, `0x895` and `0x40`, vary arithmetic flags.
ADD/SAHF seed them through RAX, then flag-preserving MOV restores the
multiplicand before capture and multiplication. Disassembly retains all
eight one-operand forms.

A CPU-1-bound worker runs every input in a preemption-disabled task and a
pinned 500-microsecond hard timer. Native C checks both complete implicit
registers, unchanged source and context. Its product oracle uses unsigned
128-bit multiplication with signed high-half corrections. Independent Python
instead multiplies unbounded signed/unsigned integers and splits the result.
CF/OF are checked with `flag_mask=0x801`. SF/ZF/AF/PF are undefined for
these instructions and remain unasserted raw observations;
`expected_arithmetic` contains only the two defined bits.

GCC 13.3.0 builds against frozen `b809cfaaf37b` headers. The existing image
is read in place: Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2
runs real KVM with `-cpu host`, four vCPUs and 512 MiB. The guest reports
AuthenticAMD, AMD EPYC 7R12 and SAHF support. This is native execution;
no LLVM replacement, BPF compilation, verifier admission or BPF JIT ran.

**Result.** One guest completes 320 calls / 160 actual hard timers. All
complete-register, defined-flag, source and context checks pass. All 160
matched MUL/IMUL pairs agree in their low product; 96 differ in their high
product and 48 differ in CF/OF. Those two defined flags agree with each
other in every call.

| Instruction | Condition for CF=OF=1 | Measured signed-rule counterexamples |
|---|---|---|
| MUL | High product is nonzero | This rule matches all 160 unsigned calls |
| IMUL | Full product differs from sign extension of the low product | 64 high-nonzero calls fit; 16 high-zero calls overflow |

At width 8, raw `255*255` gives unsigned product `0xfe01`, CF=OF=1;
signed `(-1)*(-1)` gives `0x0001`, CF=OF=0. Their low byte is equal.
Raw `255*1` gives unsigned high 0 and signed high `0xff`, yet both fit.
Raw `127*2` gives high 0 and low `0xfe` in both forms; MUL fits unsigned
while IMUL overflows the signed byte. Thus high nonzero is neither a
necessary nor sufficient condition for signed overflow.

| Operand width | Product destination | Other register bits measured |
|---|---|---|
| 8 | AX (AH is the high product) | RAX upper 48 bits retained; all RDX retained, 80 calls |
| 16 | DX:AX | Both upper 48-bit portions retained, 80 calls |
| 32 | EDX:EAX | Both upper halves cleared, 80 calls |
| 64 | RDX:RAX | Both complete registers written, 80 calls |

All calls stay on CPU 1 with explicit page-fault count zero and matching
before/after context. Task preempt count is 1. Timer counts are 65,537
(78 calls) or 65,538 (82); every timer has `in_hardirq()`=65,536 and IRQs
disabled. Elapsed medians are 40 ns for MUL and IMUL in both contexts,
including clocks, dispatch and flag seed/capture. These are not instruction
cycles or a native/BPF comparison. The 900 ns maximum remains in the CSV.
Timer-wait median is 526,305 ns (513,900–572,330), including the programmed
500,000 ns.

There are no build warnings, guest BUG/WARNING, watchdog notices, timeouts
or extraction errors. The original guest archive passes its gzip checksum.
Independent analysis recomputes all 320 complete products and CF/OF,
checks all 160 paired low products and compares all 322 raw semantic
records field-for-field with the CSV. Undefined flags supply no assertion
or compiler range fact.

**What it teaches.** Faithful lifting needs the full product, operand
signedness, implicit register footprint and defined flag mask. A low-value
comparison misses both truncated high bits and different overflow rules.
The documented [MUL](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=146)
and [IMUL](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2a-manual.pdf#page=546)
contracts describe these distinctions. Memory/aliased operands, immediate
and two/three-operand IMUL, other processors and compiled replacements
remain unmeasured.

**Evidence.** This README analyzes
`results/px3-multiply-full-product-sign-20261010-01/`. Compressed raw retains
build inputs/logs, module/disassembly, console, original guest archive,
commands, configuration/compiler facts and audit summary.
[Adjacent CSV](measurements.csv): 324 data rows, 99,625 bytes.
[Lesson](../../../../../archive/lessons/multiply-high-half-and-signed-overflow.md).
Canonical IR, BTF and images were neither copied nor changed. No whole-image
batch ran.

```sh
python3 experiments/proto/archive/native-abi/multiply-full-product-sign/run.py \
  --out results/px3-multiply-full-product-sign-<new-run>
python3 experiments/proto/archive/native-abi/multiply-full-product-sign/analyze.py \
  --out results/px3-multiply-full-product-sign-<new-run>
```
