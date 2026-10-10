# A retired assembly object need not make its linked body unavailable

An assembly census can outlive its temporary relocatable objects. Treating a
missing object path as unavailable instruction semantics loses bodies whose
exact bytes and configured sections still exist in the linked Linux image.
Recovery needs an exact extent and ABI; it cannot invent a replacement body.
[Measured recovery](../../experiments/p-asm-files/BATCH.md).

## What happened

On 2026-10-10, [2cb6da67](https://github.com/eunomia-bpf/ebpfos/commit/2cb6da677449c811c110a60cd5332dd44acba8c4)
recorded 66 WK `110731` census object paths under the removed
`.build/u-endstate-kernel`. With LLVM 18.1.3, frozen compiler, canonical
IR/features and original ELF streamed from its existing archive, the
all-120 comparison changes 3/47/70 to 11/47/62
definitions/aliases/unavailable, with none lost. Eight restored bodies
compile in scoped WK `073245`; `__fentry__`, `__sw_hweight32/64`, `ftrace_stub`
and `ftrace_stub_graph` pass canonical stock KVM admission. `copy_page`,
`__clear_pages_unrolled` and `memmove` remain unchecked because of their
pointer prototypes. [Live-input CSV](../../experiments/p-asm-files/live-assembly-20261010.csv).

Fourteen host methods pass. Separately, 1,024 configured branch/flag pairs
match native/BPF KVM family executions with deliberately retired source-object
paths, canonical native Linux and retained L1 `070ca0e24`. These fixture
executions do not execute the eight canonical Linux bodies. Raw
`results/p-live-assembly-20261010.tar.gz` retains baseline/candidate reports
and scoped records. Earlier 35/47/38 results used available relocatable
objects and different BTF, so they are a different comparison. The next full
WK run owns admission/closure attribution. [Primary report](../../experiments/p-asm-files/BATCH.md).

## Root cause

The [retained-input follow-up](../../experiments/p-asm-files/BATCH.md)
(`results/p-assembly-inputs-20261010/`, archived alongside its cited CSV)
finds a second lifetime defect: linked bytes recover instructions but lose
local literal relocations and sized recovery labels. Restoring only 29
retained `.o` files recovers 10 definitions, all 66 attributed functions matching
their original instruction extents. The old rebind tool compared against the
rebuilt `vmlinux` beside the linker map; it now reads the original ELF through
stdin. A host control places different instructions in that rebuilt file:
the archived original matches, changed original bytes reject, and missing
source archives keep the linked fallback. All-120 changes 19/47/54 to
29/47/44 with none lost. Eight of ten bodies compile; zero original admissions,
with stack, pointer and binding requirements retained. A supported literal
family matches 1,024 native/BPF KVM pairs after its original object is deleted
and restored through the same preparation path. These are input/metadata
repairs, not new instruction semantics or original-body execution. WK now
watches the preparation source and active object archive as compiler inputs.

The census held paths whose build lifetime ended before the consuming lane.
The recorded linked address/size and retained image supplied an alternative
source for the same assembled body. The recovery invokes the existing
section-aware MC/CFG path, including alternatives and exception/jump tables;
it is not a handwritten substitute for a missing function.
[C++ change](https://github.com/eunomia-bpf/ebpfos/blob/2cb6da67/tools/componentizer/plan/asm_file_batch.h).

## Options and trade-offs

Keeping every relocatable object preserves source metadata but consumes
shared disk and requires coordination of build lifetime. Rebuilding may
produce different configured code and cannot recover the old comparison.
Leaving every missing path unavailable is simple and honest, but blocks
bodies still recoverable from exact image extents. The chosen MC recovery
reuses existing bytes without canonical copies or added runtime code. It
requires decoder/source-analysis effort and retains missing-image, corrupt
object, unsized extent, missing descriptor, unknown ABI and context-state
failures. It neither weakens the verifier nor establishes a runtime speed
gain. This fits [design Compilation and Measurement](../design.md).

## Decision and rule location

The fallback lives in
[asm_file_batch.h](../../tools/componentizer/plan/asm_file_batch.h), with
[missing/corrupt/out-of-image controls](../../tools/componentizer/plan/test_asm_file_batch.py).
[Implementation](../implementation.md) owns durable canonical inputs and the
whole-image comparison; [AGENTS.md](../../AGENTS.md) owns honest scope and
shared-disk handling. A corrupt existing object retains its error rather
than silently selecting another source.

## Notice it early

Check census source paths before starting an overlay and distinguish missing
files from undecodable instructions. Preserve linked address, exact size,
configured sections and source ABI. Compare the same frozen inputs on both
arms and retain unrecovered requirements beside the restored bodies.

## Related lessons

[Canonical inputs lost from temporary storage](canonical-inputs-tmp.md),
[MC rules without image binding](mc-rule-without-image-binding.md),
[Changed linked images](changed-vmlinux.md),
[Scoped stock cohorts](partial-stock-cohort-scope.md).
