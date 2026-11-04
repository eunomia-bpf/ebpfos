# Linked instruction bytes did not retain the assembly object's relocations

Recovering an assembly function's exact linked instructions does not recover
every local literal relocation or sized recovery label from its relocatable
object. A missing object and an unsupported instruction are different compiler
failures; a byte decoder cannot invent the lost source context.

## What happened

On 2026-10-10, [e358eff5](https://github.com/eunomia-bpf/ebpfos/commit/e358eff5ba21027f7e1ba5f942ff64a296dc8749)
restored 29 retained source objects covering 66 instruction-matched functions
for the MC batch. With the same frozen LLVM 18.1.3 compiler and canonical
25-descriptor BTF/features, the all-120 census changed from 19 definitions,
47 aliases and 54 unavailable bodies to 29/47/44, with none lost. Six BLAKE/SHA
bodies and four memory routines regained definitions; eight compiled in the
scoped WK stages, with zero new original admissions. Stack, nullable-pointer,
prototype and binding failures remained. [Report](../../experiments/p-asm-files/BATCH.md),
[key CSV](../../experiments/p-asm-files/assembly-inputs-20261010.csv), raw
`results/p-assembly-inputs-20261010.tar.gz`.

The separate scalar/vector table family retained 1,024 matching native/BPF KVM
pairs after its object was deleted and restored through this preparation path;
its stock family load processed 117 instructions. The original recovered Linux
bodies were not executed. Native used canonical Linux and BPF separately used
retained L1 `070ca0e24`. This does not establish a completed whole-image gain.
[Same comparison and scope](../../experiments/p-asm-files/BATCH.md).

## Root cause

The earlier linked-image fallback recovered executable extents but local data
relocations and recovery-label sizes belonged to the source objects. Retiring
the build removed that context before the consuming batch used it. The
[retained-object comparison](../../experiments/p-asm-files/assembly-inputs-20261010.csv)
supports this input-lifetime diagnosis, rather than a new instruction rule.

The later silent mode change on a missing archive has its own
[preparation lesson](missing-source-object-fallback.md), with its three host
controls and unchanged supplied-input catalog. It supplies no additional KVM
or instruction-semantics result.

## Options and trade-offs

Keeping the full build preserves metadata at substantial shared-disk cost.
Keeping only the needed objects compressed preserves relocation context at
smaller storage and preparation effort. Reconstructing from linked bytes avoids
object storage but needs independently justified literal and recovery extents;
guessing them risks Linux source fidelity. Leaving the bodies unavailable is
honest but delays compilation. The chosen restoration adds no runtime copying
or instructions and changes no stock-verifier limits; its remaining failures
are still exposed. It fits [Design Compilation/P4/P9](../../docs/design.md). No runtime
performance result follows from this preparation repair.

## Decision and rule location

[prepare-batch.py](../../experiments/p-asm-files/prepare-batch.py) restores only
retained `source-objects/*.o`; C++
[rebind-objects.cpp](../../experiments/p-asm-files/rebind-objects.cpp) compares
their instruction extents to the original image. WK watches preparation source
and the active object archive. [AGENTS.md](../../AGENTS.md) owns shared-disk and
evidence rules; this archive is now a compiler input, not disposable old raw.

## Notice it early

Before retiring a build, distinguish instruction bytes from relocation/section
context in its consumers. Compare the same frozen compiler before and after
object restoration, keeping definitions, compilation, admission and execution
separate. The retained family test exercises the actual restored-input path.

## Related lessons

[Retired object recovery](retired-assembly-object-image-recovery.md),
[missing source-object fallback](missing-source-object-fallback.md),
[rebinding to the wrong image](assembly-rebind-used-rebuilt-image.md),
[literal read spans](mc-literal-needs-complete-access-span.md).

The [October 13 source-prototype registration/CSV](../../experiments/p-asm-files/native-source-prototypes-20261013.md)
reuses the original entry/alternative objects in place. An initial host
byte-identity assertion fails because Linux relinking moves `x86_pred_cmd` by
4,096 bytes: the original `write_ibpb` RIP-relative load gets a new displacement
to that same symbol. The corrected readback retains both raw disassemblies,
checks the unchanged archive members and the actual resolved operand, and
reports this byte difference explicitly. Registration boot success is separate
from caller admission or executing the private function. Raw:
`results/p-native-source-prototypes-20261013/`.

The October 29 [A1 JIT export](../../experiments/aot/a1/analysis.md) exposes
the same lost-context problem in verifier output. After pseudo ldimm64 tags
were cleared, numeric lookup treated an ordinary integer equal to a kernel
symbol address as a pointer. A KVM regression reproduces the wrong relocation.
The upstream verifier now retains symbolic operand origin; the shared JIT
uses that metadata and preserves scalar literals. Explicit symbolic operands
still have to match the verifier's actual value. Raw failing/passing controls
are in `results/aot-a1/scalar-before/` and `symbolic-complete/`.
