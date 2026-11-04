# NOBITS storage supplied no file-backed literal contents

A section's allocation size does not establish initialized bytes in its ELF
file. Reading an `SHT_NOBITS` section as a file-backed literal confuses storage
reserved for runtime initialization with immutable source data.

## What happened

On 2026-10-10, [b26af530](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d)
repaired an old false acceptance reproduced by a host MC-lifter control: an
eight-byte `.literal` marked NOBITS was accepted as a constant read. The new
control refuses it with a file-backed-contents diagnostic. [Whole control patch](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d),
[analysis](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/constant-sections-20261010.csv) retain the
observations in `results/p-linked-constants-20261010.tar.gz`. Sixteen host
methods pass; the all-120 overlay remains unchanged. This negative control
was not executed as BPF.

## Root cause

The address materializer had no explicit NOBITS refusal. A section extent and
read-only-looking name were insufficient evidence for file contents. No
production execution with incorrect initialized bytes is claimed.

## Options and trade-offs

Inventing zero literal bytes is easy but assumes runtime initialization and
immutability. Refusing NOBITS requires little compiler effort and preserves
Linux behavior, while withholding the unsupported body. A real typed binding
can represent allocation, initialization and later writes, with more compiler
and runtime work. Stock acceptance still needs those actual memory contracts;
no performance result follows. The refusal fits [design](../../docs/design.md), which
keeps real typed data rather than per-call copied substitutes.

## Decision and rule location

`FunctionEmitter::readOnlyAddress` in
[the C++ MC lifter](../../tools/componentizer/plan/asm_function_lifter.h)
rejects `SHT_NOBITS` before copying file contents. [Design compilation](../../docs/design.md)
owns preserving initialization semantics.

## Notice it early

Use otherwise matching PROGBITS and NOBITS fixtures. Check section type as
well as flags, size and relocation state before treating bytes as constants.

## Related lessons

[Writable rodata](elf-rodata-name-is-not-immutability.md),
[complete access spans](mc-literal-needs-complete-access-span.md),
[frozen initialization](frozen-initializer-runtime-state.md).
