# Scalar diagnostic caller layouts, 2026-10-03

The generic entry-root layout walk now accepts a finite nonempty scalar-only
layout, including access through defined callees. Previously, additional
caller inputs needed inferred pointer fields or a negative-offset prefix,
so a bounded scalar input could remain null when another output had already
been selected. These inputs now use a checked map lookup without a stack
mirror or child keys. Source function bodies, unknown scalar contents, the
4096-byte map extent, 16-key allowance and stock verifier are unchanged.
Explicit null tests retain the null input; unsupported offsets, recursion,
empty layouts and oversized extents do not qualify for this additional rule.
This is diagnostic input construction; inferred layouts do not establish
native object ownership, aliasing or external-call contracts.

The matching set contains 993 functions from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, with image
SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`
and matching linked IR
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`. Both full arms
include root rules at `bee87a2b`, caller context `0c03b248`, counter-field
imports `c434c50b`, ABI `8f6cd71e` and target inlining `90eb351a`. F/P/U,
pruning, maps, arena runtime and the KOperation table are frozen from the
existing `3a0298ea` experiment stack. Clang/LLVM is 18.1.3 and the guest uses
Linux 7.1.8 with the stock verifier and existing upstream complexity limit.

The 724 unchanged unmapped x86 preflight stops were reused; the other 269
functions were extracted once and identical unit IR was supplied to both
arms. All emitted objects were loaded afresh on the matching image.

| Full matching arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing caller layout + target inlining | 230/993 | 76/993 |
| Scalar layout rule + target inlining | 230/993 | 77/993 |
| Paired change | +0 | +1 |

`place_entity` is the only new admission; no compiled object or previous
admission is lost within the pair. Its second input now has a finite
152-byte scalar layout in map storage, beside the existing 88-byte pointer
graph for its first input. The control rejects a scalar memory dereference;
the candidate is admitted. `set_next_task_idle` advances from its scalar
memory rejection to unbounded map-pointer arithmetic and remains rejected.
The control preserves all 76 admissions from R's previous inlining result.

The prior R inlining extraction was 231 compiled / 76 admitted. This fresh
extraction loses codegen for `___task_rq_lock` (backend selection) and
`uprobe_munmap` (inline assembly), and gains `select_task_rq_fair` (previously
an inline assembly failure), in both arms. Those shared differences are
outside the paired rule effect. All raw compiler failures are retained.

The non-inlined 86-function pilot was **86 compiled / 12 admitted →
86 compiled / 13 admitted**, also adding only `place_entity` without losses.
Host layout checks cover scalar callees beside a selected output, the map
extent boundary, explicit null tests, disabling graph arguments, dynamic
addresses, recursion and empty layouts. Existing pointer-field, nested graph,
select, copy/graph-argument and opaque-leaf checks also pass. They check source
body preservation at the root pass, not native equivalence or verifier proof.

Raw paired results, frozen sources, recipes, input manifests, objects and
complete four-vCPU KVM logs are under
`results/s-busybox-scalar-callees-20261003/full/`; pilot and host logs are in
its parent directory. The six full guests use 100/100/30 cases per arm.
Every full guest reached `F_GUEST_END`, reported four CPUs and QEMU exit 0.
The minimal image subsequently reports unsupported final `ioperm` and an init
panic; the harness expects a different debug-exit code and returns 1 despite
the complete census. This is complete loader evidence, not successful guest
shutdown or execution of the source function bodies.
The replay recipe is `full/paired-shared.py`, with frozen
`full/run-driver.py` and root source variants; plugins reuse
`.build/s-busybox-pointer-fields/`. The existing image and linked IR stay
outside `results/`; no kernel build directory or image copy was added.
Completed assembly is compressed and duplicate guest filesystem trees are
removed after retaining their initramfs archives and logs.

These counts are stock-verifier admissions of synthetic caller inputs for
BusyBox-executed source functions. They do not measure composed BusyBox
execution, native-object takeover or a reduction in `D_L`. Arena compat
provides isolation, not verification.
