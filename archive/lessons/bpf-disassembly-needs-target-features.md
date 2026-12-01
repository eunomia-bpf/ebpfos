# BPF disassembly needs the emitted target features

A missing mnemonic in a default disassembler invocation does not establish
an invalid instruction. Select the emitted ISA when inspecting its bytes.

## What happened

The [kobject reference prototype](../experiments/proto/archive/loops/kobject-get-verified-steps/README.md)
compiled with LLVM 18.1.3, BPF v3, and passed 504 native / 1,008 compiled KVM
comparisons. Its stock checker independently admitted the step and accessor,
but the first report asserted that its default `llvm-objdump-18 --disassemble`
output must contain `cmpxchg`. The actual instruction appeared as `<unknown>`:
`c3 34 00 04 f1 00 00 00`. The report stopped; it did not turn that display
into a claimed load or execution failure.

Adding `--mcpu=v3` to the same disassembler invocation prints
`w0 = cmpxchg32_32(r4 + 0x400, w0, w3)` for the same bytes.
`--mattr=+alu32` also decodes this measured instruction. The report now uses
the emitted CPU for BPF and leaves native x86 disassembly unchanged.
Raw `results/proto-kobject-get-20261014-01/` retains default and feature-aware
dumps, original/final report sources, failure note and all KVM results.
No program, guest or verifier change was needed.

## Root cause

The report relied on a mnemonic without supplying the target features used
to emit the instruction. The bytes were valid for the actual verifier/JIT;
the default display did not name their 32-bit atomic form.

## Options and trade-offs

Passing the actual target is sufficient for this observed toolchain failure.
Matching any `<unknown>` line as an atomic would hide other unsupported
encodings; rejecting an executed object from display text alone confuses
reporting with admission. This repair adds no decoder or product check.

## Decision and rule location

The prototype's [extractor](../../experiments/proto/archive/loops/kobject-get-verified-steps/extract.py)
selects `--mcpu=v3` and checks the 32-bit atomic mnemonic.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest identities and execution reporting.

## Notice it early

Keep raw bytes, emitted CPU/features and the actual checker verdict beside
the displayed instruction when a report cannot find its expected mnemonic.
