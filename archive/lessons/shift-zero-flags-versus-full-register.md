# A masked-zero shift preserved flags but changed the full register

Treating an effective-zero 32-bit shift as a complete no-op would lose its
observed upper-register clearing. Recomputing flags from its unchanged low
value would also lose the source's preserved arithmetic flags.

## What happened

[494897d3](https://github.com/eunomia-bpf/ebpfos/commit/494897d320db9ff29c5893064af075e6500748b4)
published these controls on 2026-10-10.

The [prototype analysis](../../experiments/proto/archive/native-abi/shift-masked-zero/analysis.md)
and [adjacent CSV](../../experiments/proto/archive/native-abi/shift-masked-zero/measurements.csv)
cover one real four-vCPU KVM boot on 2026-10-10: QEMU 8.2.2, AMD EPYC 7R12,
Linux `b809cfaaf37b-dirty #63`, GCC 13.3.0. Native CL-count SHL/SHR/SAR run
at 32/64 bits with nine counts, four inputs and four trials in task and
hard-timer contexts. Complete registers and six arithmetic flags are captured.

All 1,728 cases / 864 actual timers pass value, defined-flag and context
checks. All 288 effective-zero 32-bit cases clear the initial `0xdecafbad`
upper half, while retaining their low value and initial arithmetic pattern
`0x895` or `0x40`. All 192 effective-zero 64-bit cases retain the entire
input and initial flags. Raw counts 0/32/64 select zero at width 32; 0/64
select zero at width 64. This is consistent across all three operations,
all inputs and both contexts. A 32-bit shift of `0xdecafbad00000001` by
raw count 32 returns 1, rather than the original full value.

The remaining 1,248 cases match masked-count results and defined CF/SF/ZF/PF;
480 effective-one cases also match defined OF. Nonzero AF and multi-bit OF
remain recorded but excluded from the oracle. Raw 33/255 demonstrate the
different 5/6-bit count masks. All operations remain on CPU 1; context is
restored. Median elapsed times are 30–50 ns including clock and seed/capture
instructions, not cycle costs.

Raw `results/px3-shift-masked-zero-20261010-01/` retains compressed logs,
module/disassembly, build inputs, launch commands and audit summary. Its
original archive passes the full checksum. All 1,730 semantic records match
the 1,732-row CSV; independent analysis iterates bit shifts to reproduce
results and defined flags. No build warning, guest warning, watchdog notice
or extraction error occurred.

## Root cause

The effective count governs low-value movement, while the executed operand
width still determines complete-register writeback. Zero-count flags retain
their incoming state instead of being recomputed from that low value.
Inference: folding solely by movement count would erase the measured upper
write; no compiler wrong-code incident was run here. [Native controls](../../experiments/proto/archive/native-abi/shift-masked-zero/analysis.md).

## Options and trade-offs

Skipping every zero-count operation is simple but loses the observed 32-bit
writeback. Recomputing flags is equally insufficient when seeded flags disagree
with the unchanged value. Explicit masked count, width and retained flags cost
compiler state handling and potentially emitted operations; their performance
was not measured. Native instruction operations must retain the same defined
effects if used under [Design KOperations](../../docs/design.md); arithmetic lifting
needs equivalent controls and stock verification, neither supplied by this
native-only run. [Measured scope](../../experiments/proto/archive/native-abi/shift-masked-zero/analysis.md).

## Decision and rule location

Count masking does not settle destination width or flag semantics. Preserve
all three when lifting the actual source instruction. The
[Intel shift reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2b-manual.pdf#page=585)
documents count masks, zero-count flag preservation and one-bit OF. These
native controls observe the additional full-register effect on this AMD host;
they do not test a compiler replacement or generalize to every operand form.
Immediate, memory, 8/16-bit and BMI2 forms and other processors are unmeasured.
No BPF admission or verifier range was established.

[Design compilation](../../docs/design.md) owns faithful machine semantics. This
lesson adds evidence, not a new rule or a product workaround. The
[fixed-register coverage lesson](fixed-register-operand-coverage.md) records
the separate historical gap in testing actual CL forms; executing native
forms here does not close that compiler gap.

## Notice it early

Seed nonzero upper bits and flags inconsistent with the low value; test raw
0/32/64 aliases and capture the whole register. Exclude undefined flags from
required results while retaining their observations. [CSV](../../experiments/proto/archive/native-abi/shift-masked-zero/measurements.csv).

## Related lessons

[Carry-ring counts](carry-rotate-mask-versus-ring-steps.md), [ordinary full
turns](full-turn-rotate-is-not-flag-noop.md), [fixed-register forms](fixed-register-operand-coverage.md).
