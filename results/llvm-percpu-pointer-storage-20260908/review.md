# LLVM per-CPU pointer storage, 2026-09-08

The source pass now sees actual pointer loads instead of opaque integer-returning
GS operation calls for eligible pointer-valued globals. It derives storage type,
extent and alignment in LLVM and emits a CPU storage root. Python authenticates
the semantic annotation and the emitted storage binding; it does not infer a
pointee or convert a scalar into an authorized pointer. Integer consumers retain
the actual loaded bits. Volatile operations remain volatile. Unknown, scalar,
constant and under-aligned storage is not transformed.

Full source image: 1,098 typed loads from current_task and one storage contract.
Full BusyBox request: 180 root relocations, 1,466 components, 146,409 instructions,
7,094 compiler-call records. All 68 focused tests pass, including real LLVM
transformation, source/CPU binding, alignment and authority rejection, and
legacy whole-arena binder rejection. Full image and portals also pass.

Independent source review found no retag or initializer substitution. It flagged
the generated root's runtime alias relationship: broader alias-based LLVM
optimization requires representing that relationship first. The existing
always-inline,verify pipeline and disabled LLVM optimization at codegen remain.
This is a source-storage improvement, not object-lifetime proof or workload
completion. The sidecar says pointer_value_authority=unproved.

Real four-vCPU compiler admission ran on the original matching compiler kernel.
It rejected the actual pointer load's subsequent credential dereference at
115057 after 471 processed instructions. Raw failure is preserved uncommitted in
../upstream-jit-busybox-compiler-20260908-llvm-percpu-v67/ per project rules. No
artifact or BusyBox PASS was produced; no authoritative full-workload gate ran.
Next work is the real stored task/credential identity and lifetime contract,
including writers, copies, allocation and reclamation. Initial init_task equality
is not an invariant: Linux's switch path writes arbitrary next_p.

The configured Qwen worker failed with a provider stream error before source
edits; assistant implemented directly. Its partial raw session remains uncommitted
in ../llvm-percpu-worker-20260908/. Kernel and research submodules were unchanged.
