# Concatenated JIT bytes lost the functions' address layout

An export containing concatenated native bytes and one entry address does not describe where each JIT function was allocated. Inferring every later address from the preceding byte length loses gaps between allocations and cannot justify mapping or execution elsewhere. The September exporter retained per-function addresses, lengths and offsets while explicitly withholding runtime publication. [Repair and scope](https://github.com/eunomia-bpf/ebpfos/commit/206f9faf212e1096b3c0f330eed51a8807a3f99d).

## What happened

On 2026-09-08 [206f9faf](https://github.com/eunomia-bpf/ebpfos/commit/206f9faf212e1096b3c0f330eed51a8807a3f99d) changed the old compiler-export format from version one to two. Its C exporter had queried JIT symbol addresses and function lengths but did not preserve their table in the exported artifact. The repair adds a record per function, containing its compiler-guest address, offset into concatenated bytes and byte length, and checks coverage of the returned JIT byte count. The Python reader retains those distinctions, rejects overlapping address extents and inconsistent byte extents, and returns the original function bytes. Its controls include two scattered functions and malformed layouts whose checksums are otherwise consistent. [C exporter and full patch](https://github.com/eunomia-bpf/ebpfos/commit/206f9faf212e1096b3c0f330eed51a8807a3f99d), [whole reader](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/tools/component-gen/upstream_jit_artifact.py), [fixture](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/tests/target-upstream-jit-request/test_jit_artifact.py).

The retained four-vCPU v53 artifact was 1,351 bytes. Its [export table](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/results/upstream-jit-busybox-compiler-20260908-function-layout-v53/upstream-jit-export.json) describes 311 native bytes at `0xffffffffa0000028` and 24 at `0xffffffffa0000188`, stored consecutively at file-code offsets zero and 311. Calculated from those addresses and lengths, the guest allocations have a 41-byte gap; that gap is not an extra 41 exported code bytes. The [whole serial log](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/results/upstream-jit-busybox-compiler-20260908-function-layout-v53/stdout.log) records modified Linux 7.1.8+, four CPUs and a compiler-export pass. The [identity](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/results/upstream-jit-busybox-compiler-20260908-function-layout-v53/identity.txt) records dirty parent `0c0023ee`, clean kernel `b9f21ad1`, KVM and donor assistance. Raw: `results/upstream-jit-busybox-compiler-20260908-function-layout-v53/`.

The [task record](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md) attributes 44 focused tests, C-export/reader interoperability and a reader check on the retained guest artifact; it explicitly avoids claiming a second unchanged guest run after reader integration. The actual table says `execution_ready=false` and compiler-export-only. The projection had 592 translated bytes and two native functions, not complete executed Linux closure; compiler-guest addresses were neither host mappings nor admitted successor addresses. The historical runner's [reader integration](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/scripts/run-upstream-jit-compiler-kvm.sh) consumes an export, not a published operating system. No missing runtime execution witness is supplied here.

## Root cause

The current 2026-10-10 [375525a9](https://github.com/eunomia-bpf/ebpfos/commit/375525a9)
[private-subprogram control](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/analysis.md)
observes the same reporting distinction without reviving native placement:
1,041/1,945 exported caller/callee bytes are concatenated, while actual JIT
addresses include allocation gaps. A relative call decoded at the export's
file offset cannot identify the live callee address. The retained metadata
and [64-row extract](../../experiments/proto/archive/native-abi/private-stack-subprogram-nmi/measurements.csv)
report actual function addresses and allocation bases separately. Raw:
`results/px3-private-stack-subprogram-nmi-20261010-03/`. These are observations
of already stock-loaded programs, not permission to remap their bytes.

The export conflated byte-stream order with virtual-address layout, dropping function information that the kernel query had already returned. Inference: a consumer reconstructing later function addresses as contiguous would get this actual two-function layout wrong; the record does not claim such a consumer executed the bad reconstruction or caused a crash. [Original and revised exporter](https://github.com/eunomia-bpf/ebpfos/commit/206f9faf212e1096b3c0f330eed51a8807a3f99d), [retained table](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/results/upstream-jit-busybox-compiler-20260908-function-layout-v53/upstream-jit-export.json).

## Options and trade-offs

Keeping only concatenated bytes gives a smaller report but loses the real address relationships. Recording per-function extents costs export space and reader work while preserving what the stock JIT actually produced; checksums alone cannot replace that structural information. Remapping native bytes would additionally require every call, external dependency and fault record to remain correct, and the export does not establish those obligations. Today's product uses actual stock loading/linking and a compiled component runtime, rather than this retired private native-placement route. Reporting the real layout helps diagnosis without granting new admission or changing Linux semantics; no runtime performance comparison was measured. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/206f9faf212e1096b3c0f330eed51a8807a3f99d), [design Compilation, Loading and linking, P3/P4/P6](../../docs/design.md), [placement dependency lesson](jit-tailcall-dependency-closure.md).

## Decision and rule location

The historical artifact reader now preserves the observed function layout and refuses inconsistent layouts; runtime publication remained **open in that record**. The native-placement/export route is retired, not a new project JIT or code cache. [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest identities and prohibits a private JIT/cache; [design compiled runtime](../../docs/design.md) owns real component calls and lifetime. Current complete compiled closure remains **open** in [implementation.md](../../docs/implementation.md), independent of parsing this old export correctly.

## Notice it early

Keep file offsets, compiler-guest virtual addresses and eventual runtime mappings separate when interpreting JIT output. Use at least two functions whose observed allocations are not contiguous, and inspect the full table rather than only an entry address or total byte count. A decoded export is not an executed component. [Scattered-layout fixture](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/tests/target-upstream-jit-request/test_jit_artifact.py), [actual v53 scope](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/results/upstream-jit-busybox-compiler-20260908-function-layout-v53/upstream-jit-export.json).

## Related lessons

[Private subprogram frames](private-stack-subprogram-nmi.md),
[entry/helper text copies](px2-entry-helper-text-sharing.md),
[JIT placement dependencies](jit-tailcall-dependency-closure.md).


October 19 [scalar-boundary call audit](../experiments/p-asm-files/scalar-imports-20261019/analysis.md) initially filtered away adjusted-address disassembly, then found zeroed bytes because an objcopy section flag list omitted `contents`. Preserve section contents, assert the ELF section round-trips to the captured bytes, and use the export table's actual load address and root offset. The corrected 227-byte capture decodes three direct native calls ([extract](../experiments/p-asm-files/scalar-imports-20261019/direct-calls.csv)); decoded instructions establish neither execution nor per-call cost.
