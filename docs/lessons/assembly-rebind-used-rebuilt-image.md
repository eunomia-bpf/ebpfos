# Assembly rebinding compared against a rebuilt image

A linker map and a neighboring `vmlinux` path can outlive the build they
originally described. Comparing restored assembly objects against that newer
file can accept or refuse a different body from the one in the compiler's
frozen source census.

## What happened

On 2026-10-10, [e358eff5](https://github.com/eunomia-bpf/ebpfos/commit/e358eff5ba21027f7e1ba5f942ff64a296dc8749)
changed assembly preparation from the `vmlinux` beside the map to the original
ELF streamed from its retained archive. The C++ reader uses `getFileOrSTDIN`
and retains the image buffer while resolving exact symbol bytes. The old
selection defect and correction are explicit in that source patch.

The committed host control creates two same-extent bodies with different XOR
immediates, puts the second image at the neighboring `vmlinux` path, and restores
the first object's bytes. The original archive matches; the changed archive
is refused. A missing object archive keeps the linked fallback. This is a host
input-selection control, not an executed kernel miscompilation.
[Fixture](../../experiments/p-asm-files/test_prepare_batch.py),
[report](../../experiments/p-asm-files/BATCH.md),
[CSV](../../experiments/p-asm-files/assembly-inputs-20261010.csv), raw
`results/p-assembly-inputs-20261010.tar.gz`.

## Root cause

The old code derived the comparison image's path from the map's directory,
assuming the file still belonged to the original census. The patch identifies
that file as rebuilt; equal symbol extents do not make changed instructions
equal. The exact old rejection/acceptance history for every canonical body is
not recovered by this fixture. [Old/new selection and control](https://github.com/eunomia-bpf/ebpfos/commit/e358eff5ba21027f7e1ba5f942ff64a296dc8749).

## Options and trade-offs

Reusing a nearby path is cheap but compares against mutable build state.
Rebuilding the old image costs effort and can change configured bytes. Retaining
and streaming the existing original image preserves the comparison without
duplicating canonical storage. Refusing unavailable originals is conservative
but loses recovery. The chosen stream adds only preparation/read cost, no
runtime work or verifier changes, and fits [Design source equality and
measurement](../design.md). This check catches the observed wrong-input bug;
it is not a new generic signature or provenance requirement.

## Decision and rule location

The explicit archive/member selection lives in
[prepare-batch.py](../../experiments/p-asm-files/prepare-batch.py), and byte
comparison remains in the C++ reader. The fixture above owns the regression
control. [AGENTS.md](../../AGENTS.md) owns preserving canonical inputs in place.

## Notice it early

Keep the selected map, original image and assembled object together as the
actual comparison inputs. Put a different same-sized body at the old implicit
path in the host control; a simple missing-file test would miss this bug.

## Related lessons

[Changed vmlinux](changed-vmlinux.md),
[lost relocation context](linked-instructions-lost-relocation-context.md),
[retired object recovery](retired-assembly-object-image-recovery.md).
