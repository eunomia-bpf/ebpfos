# Carry-rotate masking and movement count are different facts

A rotate-through-carry uses an extra bit of state, and its count is not
simply the raw input modulo that state's width. Reducing the movement count
to zero also did not establish unchanged OF in the measured narrow forms.

## What happened

[ee52be0f](https://github.com/eunomia-bpf/ebpfos/commit/ee52be0fe861de9fd90f0c6967bbe6addf67c90e)
published these controls on 2026-10-10.

The [prototype analysis](../../experiments/proto/archive/native-abi/rotate-carry-count/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/rotate-carry-count/measurements.csv)
cover one real four-vCPU KVM boot on 2026-10-10: QEMU 8.2.2, AMD EPYC 7R12,
Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0. Native CL-count RCL/RCR run at
8/16/32/64 bits with ten count slots, three inputs and both initial carry
values in task and hard-timer contexts. All 960 cases / 480 timers pass
value, defined-flag and context checks.

Byte/word forms mask CL to five bits, then reduce modulo 9/17. Wide forms
only mask to five/six bits. Counts 33/65 therefore select one movement at
32/64 bits rather than zero. Incoming CF participates in every result;
SF/ZF/AF/PF remain unchanged. All 312 masked-one cases match defined OF.
Another 48 narrow cases have one movement after ring reduction but a
larger masked count: observed OF happens to match the count-one controls,
but it is not asserted or promoted to a defined result.

Of 360 zero-movement cases, all 312 masked-zero cases preserve the six
arithmetic flags. The 48 byte/word counts 9/17 retain the complete
destination and CF/SF/ZF/AF/PF, yet 20 change OF: eight RCL and twelve RCR.
RCL8 of `0xdecafbad12340083`, initial CF=1/OF=1, by count 9 retains the
value/carry but clears OF. Every zero-movement 32-bit form clears the
upper destination half (96 cases); other widths retain it (264 cases).

All operations remain on CPU 1 and restore their observed context. One
hard callback's preempt count includes an additional `0x100` field; its
origin is untraced and the raw record is retained. Median elapsed times
are 40 ns including clock/flag instructions, not cycle costs. Raw
`results/px3-rotate-carry-count-20261010-01/` retains compressed logs,
module/disassembly, build inputs, commands and audit summary. The original
archive passes its checksum; all 962 semantic records match the 964-row
CSV. Independent analysis uses whole-ring integer rotation to reproduce
values/carries and defined flags. No warnings or extraction failures occurred.

## Root cause

Masking precedes the narrow carry-ring reduction. The reduced movement count
does not replace the masked-count condition for defined overflow, and operand
width still governs upper-register writes. The [independent ring recomputation](../../experiments/proto/archive/native-abi/rotate-carry-count/analysis.md)
supports the observed values and carries, without assigning a required value
to undefined OF or explaining the untraced context-count anomaly.

## Options and trade-offs

One raw modulo `(width+1)` rule is cheap but changes the measured wide cases.
A no-op for zero reduced steps also conflates unchanged value/carry with flag
definedness and full-register writeback. Keeping incoming CF, masked count,
movement count and width separately takes compiler effort and may add scalar
operations; no replacement timing was measured. Arithmetic lifting must
preserve defined Linux instruction effects and stock acceptance; a permitted
single-instruction KOperation must do likewise. [Design Compilation/KOperations](../../docs/design.md),
[native limits](../../experiments/proto/archive/native-abi/rotate-carry-count/analysis.md).

## Decision and rule location

Keep incoming carry, count masking, reduced movements, flag-definedness
and full-register writeback distinct. The
[Intel rotate reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=525)
specifies separate narrow/wide count rules and tests the masked count for
OF. Its zero-bit description alone does not support inferring retained OF
from zero reduced movements. Undefined observed OF bits impose no required
value on a replacement and establish no verifier bound.

[Design compilation](../../docs/design.md) owns faithful machine semantics; this
is native evidence, not a new rule, a compiler fix or BPF admission.
Immediate, memory, high-byte and ordinary rotates, other processors and
compiled replacements remain unmeasured. The related
[masked-zero shift lesson](shift-zero-flags-versus-full-register.md) records
the separate 32-bit destination effect without a carry ring.

## Notice it early

Test width, width+1, count-mask aliases and both incoming carry values.
Record masked counts separately from movements and compare complete registers
and only defined flags. The [CSV](../../experiments/proto/archive/native-abi/rotate-carry-count/measurements.csv)
keeps zero masked counts distinct from 9/17-ring full turns.

## Related lessons

[Masked-zero shifts](shift-zero-flags-versus-full-register.md),
[ordinary full turns](full-turn-rotate-is-not-flag-noop.md),
[complete operands](fixed-register-operand-coverage.md).
