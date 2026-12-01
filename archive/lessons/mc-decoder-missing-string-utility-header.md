# The standalone MC helper omitted its string utility header

A small decoder can fail before decoding any instruction when it uses a library utility without including the declaring header. A build failure supplies no opcode coverage or compiler result.

## What happened

The 2026-10-10 [MC-index probe](https://github.com/eunomia-bpf/ebpfos/commit/9649df012af40acf54b0f7026697393e87e33db3) retained `decoder-build.log`: calls to `utohexstr` at lines 51 and 61 failed as undeclared identifiers. `reproduction.txt` identifies the omitted StringExtras include. The corrected isolated LLVM 20.1.2 helper decoded nine LKGS sites, while the LLVM 18.1.3 compiler's all-120 overlay stayed unchanged and the candidate was withdrawn. [Analysis and CSV](../../experiments/p-asm-files/BATCH.md), [archive record](../history/data/p-mc-index-20261010.tar.gz.md), raw `results/p-mc-index-20261010.tar.gz`. No compiler/guest run was performed for this lessons review.

## Root cause

The helper used LLVM's hexadecimal string utility without its declaration. This is separate from the full compiler's LLVM 20 API incompatibilities and from missing incoming caller facts.

The [October 14 memory-requirement controls/CSV](../../experiments/v-verifier/RETAINED-MEMORY-REQUIREMENTS-20261014.md)
repeat this include trap in a shared header: the standalone nonnull test cannot
name `dwarf::DW_TAG_*` without `llvm/BinaryFormat/Dwarf.h`, although the product
translation units include it transitively. The direct include repairs all 144
controls; both rebuilt product plugins remain byte-identical. The initial
build log and repaired checks remain in `results/v-nullable-regressions-20261014/`.

## Options and trade-offs

Including the declaring utility header is a small preparation repair that preserves the output format and adds no runtime instruction or verifier cost. Reimplementing formatting adds redundant code and risks report differences; relying on transitive includes leaves the dependency fragile. This fits automatic C++ compiler tooling under [Design P2](../../docs/design.md), but affects neither Linux semantics nor admission. No performance measurement isolates it.

## Decision and rule location

The corrected helper remained a withdrawn diagnostic. Its reproduction note retains the repair; [Design Compilation](../../docs/design.md) owns product compiler code. This creates no new product gate.

## Notice it early

Compile the standalone translation unit with its actual includes and chosen library headers. Keep this first build log distinct from completed decoding output.

## Related lessons

[LLVM compiler API compatibility](newer-mc-decoder-does-not-port-compiler-apis.md), [frozen header layout](../../docs/dev/lessons/frozen-compiler-header-layout.md).
