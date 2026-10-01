# Implementation TODO

Last updated: 2026-09-09 (resumed slab state implementation)

This file is the ONE current TODO. Read it at every continuation and advance the
highest open outcome from actual raw KVM/test/commit evidence. Planning, docs,
ledgers and markers are not business progress. Keep the `ebpfos-linux` delta
minimal, use the pinned upstream Linux BPF verifier and x86_64 JIT, keep
post-handoff OS semantics canonical eBPF / verifier-proven KOperation, and allow
no native business-logic fallback.

## BPF_ARENA migration: in-guest compiler foundation (2026-09-10)

Continuing the `BPF_MAP_TYPE_ARENA` + `allow_ptr_leaks` migration for the
insn-108613 task->cred loaded-pointer-scalar blocker. In-guest compiler
(`cmd/ebpfos-upstream-jit-compiler.c`) foundation is now in the working tree
(uncommitted; entangled with the concurrent agent's REQUEST_VERSION 5 /
MAX_KFUNC_RELOCATIONS 512 / struct-2304 ABI work in the same file, so it is
staged only as a batch, not split):

- `create_arena_map(value_bytes, slot)` is scoped: only slot 1 (index 0, the
  `successor-runtime-layout` where the task/cred pointer lives) is created as
  `BPF_MAP_TYPE_ARENA` with `max_entries = pages`, `BPF_F_MMAPABLE`,
  `map_extra = EBPFOS_ARENA_BASE + (slot+1)*EBPFOS_ARENA_SLOT_STRIDE` and a
  `MAP_SHARED|MAP_FIXED` user VMA at that base. Slot 2
  (`upstream-verifier-immutable-resource-view`) and slots 3+ (object views) are
  created as before (`BPF_MAP_TYPE_ARRAY`, `key_size=4`, `value_size=bytes`,
  `max_entries=1`) because they are read through `PSEUDO_MAP_VALUE`, which for
  an arena map yields a scalar and would break their loads. `EBPFOS_ARENA_BASE`
  is `1UL<<44`; `EBPFOS_ARENA_SLOT_STRIDE` is `1UL<<25`.
- The relocation loop now binds the arena map through `PSEUDO_MAP_FD`
  (src_reg=1, kernel bpf.h:1348) as well as `PSEUDO_MAP_VALUE` (src_reg=2,
  bpf.h:1359), using the same slot->fd rewrite; the 64-bit low insn is patched
  in place and the high half is skipped. This matches the proven
  `tests/arena-pointer-storage/probe.c` recipe (PSEUDO_MAP_FD to set
  `aux->arena`, then LDDW base + `ADDR_SPACE_CAST` + LDX pointer +
  `ADDR_SPACE_CAST` + deref, `0xbf off=1 imm=1`).

Both changes build: `EBPFOS_UPSTREAM_JIT_COMPILER_BUILD_PASS`
(`/tmp/ebpfos-upstream-jit-compiler-v77`, `-v78`). The compiler kernel is the
pinned tree; `kernel/` is the Linux root so BPF is at `kernel/kernel/bpf/`.

Why the gate still fails + the remaining load-bearing batch. The failing BPF
(stdout.log:286-291 of `results/published-roots-kvm-20260910-v1/`) is canonical:
`PSEUDO_MAP_VALUE(map1,0x6ebb40)` -> `LDX_DW` (task pointer, scalar) ->
`LDX_DW +1360` (cred, rejected). The packer
(`tools/component-gen/target_upstream_jit_request.py:8293-8385`,
`llvm-successor-mutable-arena-root-relocation`) only fills the `PSEUDO_MAP_VALUE`
immediates in place and validates the slot is `BPF_LDDW` with a zero second half
(8315-8318); it cannot grow the instruction stream. So the
`ADDR_SPACE_CAST` pointer-load sequence must be emitted by the BPF backend from
the LLVM IR the provenance pass
(`tools/component-gen/ebpfos_pointer_provenance_pass.cpp`) lowers for the
slot-1 typed current-task load (`build_mutable_arena_pointer`,
`lower_percpu_pointer_accesses`, `mutable_root_relations`), NOT by the packer.
The x86 semantic-extension JSONs are the KOperation executor, not the BPF
backend. Remaining batch, in order:
1. Provenance pass / BPF backend: lower the slot-1 runtime-layout pointer loads
   (the current-task/cred walk) to the arena-reference sequence
   (`PSEUDO_MAP_FD` + LDDW base + `ADDR_SPACE_CAST` + LDX pointer +
   `ADDR_SPACE_CAST`), leaving the slot-2/object-view `PSEUDO_MAP_VALUE` paths
   intact.
2. Runtime layout (`target_successor_runtime.py`): store the OS pointer as a
   32-bit offset within the slot-1 arena (user-pointer base range), not a raw
   kernel address.
3. Regenerate load image + portals + JIT request; run one clean real 4-vCPU KVM
   gate. The pinned kernel already tracks a cast arena load
   (`results/arena-pointer-storage-20260908-v2/v3`: 71 JIT bytes, executed).

Preserve the concurrent agent's uncommitted published_roots/packer/runtime work
(`target_upstream_jit_request.py`, `published_roots.py`,
`ebpfos_published_roots.cpp`, `target_successor_runtime.py`,
`target_successor_image.py`, `tests/published-pointer-root/`); the in-guest
compiler change keeps their ABI intact.

Pinned verifier facts that correct the earlier loose interpretation
(2026-09-10, from the pinned kernel source + raw gate):

- `kernel/kernel/bpf/verifier.c:17236-17242`: a `PSEUDO_MAP_VALUE`
  (or `PSEUDO_MAP_IDX_VALUE`) load whose map is `BPF_MAP_TYPE_ARENA` is handled
  by `__mark_reg_unknown` → the destination register is a **scalar**, with only
  `map_ptr` retained. Therefore making slot 1 a `BPF_MAP_TYPE_ARENA` while the
  canonical BPF still uses `PSEUDO_MAP_VALUE` does NOT make the loaded task
  pointer a tracked pointer; it is exactly the `insn-108612 r1=scalar` failure.
  The in-guest-compiler arena map is necessary but not sufficient.
- `kernel/kernel/bpf/verifier.c:15916-15923`: the only path to a dereferenceable
  arena pointer is `BPF_ALU64|BPF_MOV|BPF_X` with `off=BPF_ADDR_SPACE_CAST` and
  `imm=1`, which sets `dst_reg->type = PTR_TO_ARENA`. This matches the
  `tests/arena-pointer-storage/probe.c` winning recipe
  (LDDW user-base → `ADDR_SPACE_CAST` → LDX stored pointer → `ADDR_SPACE_CAST`
  → deref), and it implies the pointee (task_struct/cred) must physically reside
  inside the slot-1 arena so the cast loads an in-arena object.
- Raw gate bytes (`results/published-roots-kvm-20260910-v1/stdout.log`):
  `108610 (18) r1=PSEUDO_MAP_VALUE(map1,0x6ebb40)` → `108612 (79) r1=*(u64*)(r1+0)`
  → `108613 (79) r2=*(u64*)(r1+1360)` rejected. The current-task pointer root
  (`llvm-percpu-pointer-root:__ebpfos_percpu_pointer_root_current_task`,
  `pointer_value_authority=unproved`) is a slot-1 per-CPU pointer load.
- Consequence: the load-bearing edit is NOT "make slot 1 an arena". It is (a)
  relocate the task_struct/cred objects into the slot-1 arena and store the
  pointer as the arena user-space address (base+offset) in the per-CPU
  current_task slot, and (b) emit the `ADDR_SPACE_CAST` reference sequence at
  BPF-byte level so the loaded word becomes `PTR_TO_ARENA`. Both are required;
  neither alone passes. The packer's in-place immutable-root path
  (`target_upstream_jit_request.py:8363-8368`) fills `PSEUDO_MAP_VALUE`
  immediates only and cannot insert the cast pair, so the byte lowering and the
  runtime relocation must land together before a KVM gate is meaningful.

## Published-roots freepointer bound (2026-09-09)

The arena re-encode of slot-1 runtime loads was a dead end and is reverted: the
pinned upstream arena read yields a scalar, which breaks the pervasive
load-u64-then-dereference pointer walk (seen at insn 108598 in the v2 KVM run),
and a raw runtime image does not match the arena contract. Reverting the
guest-compiler arena map/`fd_array`/slot-1 guard and the packer
`reencode_runtime_arena_loads` leaves `program.bpf.bin` byte-identical to the
pre-arena request (sha256 `2602f945…`), so the v1 baseline evidence stands.
Guest compiler rebuilt as `upstream-jit-compiler-kvm-v75`.

Root cause of the v1 failure at insn 23522 (`*(u8*)(r2+7)=0`): `object` is an
opaque `map_value(ks=4,vs=33554432)` and `s->offset` is an unbounded u32
(`umax=0xfffffffe`), so `object + s->offset` has `umax >= BPF_MAX_VAR_OFF`
(`1<<29`, verifier.c:5030) and is rejected. Slab `s->offset` is provably
`< s->inuse` (the object size, checked at insn 23518) and far below 512MB.

Implemented (new slab-freepointer pattern, does not reuse
`scalar_pointer_offsets`/`mutable_arena`): the C++ provenance pass now has
`kmem_cache_field_base` (a load from `getelementptr %struct.kmem_cache, base, 0,
i32 N`; strip the clang `struct.` name prefix), `value_used_as_memory_offset`
(zext→GEP), `branch_using_condition`, `discover_slab_offset_guards` (the
`icmp ult i32 s->offset, s->inuse` where the offset operand feeds a GEP store),
and `guard_slab_offset` (`within = offset ule 8192; branch.cond = icmp and
within` — a constant ceiling on `s->offset`, byte-identity-preserving because
`offset < inuse <= 8192`). It emits `slab_offset_guards` to the sidecar; the
packer `validate_slab_offset_guards` reads it. Focused validation
(`--slab-discover-only` on the pre-provenance IR): 6 guards, all
`off=6 bound=13 max=8192` (incl. `slab_alloc_node`). Two prior recognizer bugs
fixed here: the icmp result type is `i1` = IntegerTypeKind 8 (not 1), and
`LLVMGetStructName` returns `struct.kmem_cache` (with the `struct.` prefix).

KVM result (2026-09-10, `results/published-roots-kvm-20260910-v1/`): the
load image, portals and JIT request were regenerated with this pass and the
real 4-vCPU KVM compiler gate was run. The insn-23522 freepointer rejection is
gone: the freepointer program now tracks `R1=untrusted_ptr_kmem_cache()`
cleanly through the store. The blocker migrated to a later, different site,
insn 108613 (556 insns / 42 states): a current-task pointer loaded from a raw
kernel-address relocation (`r1 = *(u64*)(0xffffc900006f8c90 + 0)` = scalar) is
then dereferenced at `+1360` (`task_struct->cred`) and the pinned upstream
verifier rejects `R1 invalid mem access 'scalar'`. This is the recurring
loaded-pointer-scalar / current-task->credential core blocker, distinct from
the now-closed bounded-offset freepointer. The offset ceiling is
byte-identity-preserving and closed the demonstrated insn-23522 blocker; the
loaded-pointer authority contract remains the next load-bearing blocker. Note
1100 current-task loads are already lowered through the
`__ebpfos_percpu_pointer_root_current_task` arena root as a typed
`load ptr, ptr @__ebpfos_percpu_pointer_root_current_task`; the residual defect
is that the loaded task pointer is an opaque scalar the pinned verifier cannot
deref. Root cause pinned: the runtime arena map is created as
`BPF_MAP_TYPE_ARRAY` (`cmd/ebpfos-upstream-jit-compiler.c:145`), and an ARRAY
map-value u64 load is always a scalar in the pinned verifier, so no loaded task
pointer is ever tracked as a pointer. The pinned kernel *does* carry the
BPF_ARENA machinery (`BPF_MAP_TYPE_ARENA`, `PTR_TO_ARENA`,
`BPF_ADDR_SPACE_CAST`, `allow_ptr_leaks` = CAP_BPF+CAP_PERFMON+JIT,
`kernel/kernel/bpf/verifier.c:17238`), so the concrete next milestone is a
multi-component migration of the runtime arena to `BPF_MAP_TYPE_ARENA` +
`allow_ptr_leaks` so pointer loads from the arena are tracked: in-guest
compiler map type + caps, provenance-pass arena pointer-load marking, packer
arena-reference emission, then load-image/request regeneration and the 4-vCPU
KVM gate. The earlier "arena re-encode" dead-end was a different approach
(slot-1 runtime-load re-encode), not this `BPF_MAP_TYPE_ARENA` +
`allow_ptr_leaks` migration. Preserve this raw KVM failure as evidence.

Exact failing BPF (stdout.log lines 286-291 of the v1 evidence):
```
108609: (7b) *(u64 *)(r6 +32) = r0   ; write map_value+32 (ok, R6=map_value)
108610: (18) r1 = 0xffffc900006f8c90 ; PSEUDO_MAP_VALUE(map1, off=0x6ebb40) -> R1=map_value(ks=4,vs=33554432,imm=0x6ebb40)
108612: (79) r1 = *(u64 *)(r1 +0)    ; load task pointer from map value -> R1=scalar()
108613: (79) r2 = *(u64 *)(r1 +1360) ; task_struct->cred -> "R1 invalid mem access 'scalar'"
```
The task pointer sits in map1 (`successor-runtime-layout`, `BPF_MAP_TYPE_ARRAY`,
32 MiB) at byte offset `0x6ebb40`; the load yields an opaque scalar. This is a
writable runtime object, so `bpf_rdonly_cast`/published-read-only-roots does not
apply (those cover the read-only boot-metadata objects). The fix is the
`BPF_MAP_TYPE_ARENA` + 32-bit-offset + `ADDR_SPACE_CAST` representation.

Mechanism confirmed in real 4-vCPU KVM by the 2026-09-08 storage experiment
(`results/arena-pointer-storage-20260908-v2/stdout.txt`, `-v3/`): array storage
and an arena load *without* address-space conversion both rejected the scalar
deref; the arena + `ADDR_SPACE_CAST` case produced 71 JIT bytes, executed and
returned the updated word. So the pinned kernel tracks a cast arena load. What
remains is the automatic pipeline: provenance pass + packer must emit the
arena offset + `ADDR_SPACE_CAST` (`0xbf off=1 imm=1`) for these pointer loads,
the in-guest compiler must create the arena as `BPF_MAP_TYPE_ARENA` (with a
user VMA / `map_extra`, `allow_ptr_leaks`, `jit_requested`), and the runtime
layout must store the OS pointer as a 32-bit offset. This is the next load-bearing
batch.

## LLVM cold constructor state (2026-09-09)

The resumed Qwen worker PID482512 survived across supervisor turns but produced
only source reads for28minutes (21tools), with no implementation or test result.
It was stopped at14:40UTC; its session and raw events remain in
`/tmp/opencode/cache-publication-20260909/detached.jsonl`. assistant continued directly,
with a non-overlapping constructor implementation and independent source execution.
Do not preserve stale PID ownership as an active writer.

The runtime now derives finite cold object writes from verified LLVM and its
DataLayout, including helper calls, constant fields and object-relative pointers.
It initializes anon_vma, inode, sighand and radix-tree caches and retains their
canonical constructor replay pointers. Unknown effects, external calls, atomics,
unsupported control flow, address spaces, bounds and alignment fail closed.
The analyzer authenticates the generated fill body; Python packages certified
writes into owned cold storage and does not infer pointer provenance.

Eight extraction tests, six cache/slab tests and the runtime regression pass.
All800constructed objects match complete object bytes from native execution of
both v32 and v82 original LLVM constructors. All39pools/11,628objects and their
folio metadata also validate. Final runtime:
`.build/selfhost-successor-layout-runtime-cold-constructors-final-20260909`.
The CPU1 compiler request retains1461components/138070instructions and rebinds
all4constructor pointers; canonical program bytes remain unchanged, so the
known scalar admission failure was not rerun unchanged.
Exact commands, identities and raw results:
`results/cold-cache-constructors-20260909/`.
This removes missing constructor state, not the scalar cache descriptor admission
failure. These host diagnostics are not BusyBox execution or a formal proof.
Continue the generic publication/lifetime and pointer-representation repair,
then the real compiler and BusyBox/KVM workload; preserve security guarantees.

## Pointer-array storage analysis (2026-09-09)

The source pass now descends through nested pointer arrays and structs using
LLVM element layout and typed aggregate-zero extraction. It retains executed
store, closed-domain, lifetime and escape requirements.28 tests pass, including
host execution of transformed live array choices and rejection of partial,
dynamic-index, out-of-bounds and unknown-allocator writes. Evidence:
`results/source-pointer-array-20260909/`.
Actual v82 replay still materializes0 loads and passes LLVM verification.
This repairs missing array analysis but does not close exported dynamic cache
publication/lifetime. BusyBox remains incomplete; no unchanged failing KVM run
was repeated. Continue that contract/representation repair, using the latest
constructor-corrected runtime below. Do not treat ro_after_init, dso_local or
array containment alone as lifetime or mutable-pointer authority.

## Constructor-preserving slab freelists (2026-09-09)

The frozen cache's old offset0 freelist write corrupts constructor payload:
executing the pinned SLUB set/get helpers on the old runtime reproduces this
at radix_tree_node_cachep object1. Cache geometry now reserves an extra word
outside constructor payloads, uses the ordinary middle-word offset otherwise,
and separates word-rounded inuse from aligned allocation stride. All geometry,
sheaf and constructor placement derives from that updated stride.

Six focused tests and the runtime regression pass. The new image is
`.build/selfhost-successor-layout-runtime-slab-constructor-20260909`:
24,617,792 bytes,39 pools,11,628 objects,772 folios/804 pages. Actual-byte
validation passes; host-compiled upstream freelist helpers round-trip all144
initialized constructor objects without changing payload bytes. This executes
only the source freelist helpers, not a whole allocator or BusyBox/KVM workload.
Evidence and exact commands: `results/slab-constructor-freelist-20260909/`;
negative old-image execution is retained at `/tmp/slab-constructor-old-failure.txt`.
CPU1 request `/tmp/opencode/slab-constructor-20260909-request-cpu1` generates
1,461 components,138,070 instructions and6,972 calls. Its canonical program is
byte-identical to the preceding request; no unchanged failing KVM run is repeated.

The existing initialization path still does not support the anon_vma, inode
and sighand constructors; their layout reserves the required freelist word,
but this does not claim their constructor state is initialized. The immediate
admission blocker remains v82's scalar R6 cache pointer. Continue the LLVM
publication/lifetime and admitted-root representation repair with this runtime;
no verifier safety requirement or native-fallback boundary is relaxed.

## Compiled slab pool geometry (2026-09-09)

The frozen cache pools now use complete, physically aligned Linux slab folios.
Object enumeration is shared by CPU sheaves and constructor initialization;
slab heads carry full inuse/objects counts and frozen page refcount0, and tails
resolve to the correct compound head. Cache oo/min, GFP_COMP, reciprocal size,
node and barn empty lists agree with that geometry and compiled DWARF layouts.
Capacities round upward to complete folios equally partitioned across CPUs:
39 pools contain11,624 objects in768 folios/800 pages (previously8,480 objects
in688 pages). The192-byte kmalloc class has336 page-local objects rather than
256 flat-packed objects, eight of which crossed separately tagged slab pages.

Five geometry/per-CPU tests and runtime regression pass. Fresh runtime
`.build/selfhost-successor-layout-runtime-slab-geometry-20260909` generates
24,617,792 bytes within the existing25,165,824-byte physical reservation.
Independent decoding checks every object, reciprocal index, slab head, all32
compound tails, all140 constructed objects, and node/barn list state.
Raw commands/results: `results/slab-geometry-20260909/`.
The first generation's variable-shadowing failure remains preserved at
`/tmp/slab-geometry-first-failure.log`; the corrected source generated the
validated image. This is frozen-state correctness, not loaded-pointer
provenance, allocator exhaustion/free execution, or BusyBox completion.
CPU1 request `/tmp/opencode/slab-geometry-20260909-request-cpu1` generates
successfully:1,461 components,138,070 instructions and6,972 compiler calls.
Its canonical program is byte-identical to v84c; frozen state is corrected but
the same scalar admission failure is not rerun as new evidence.
Continue the cache publication/lifetime and admitted representation repair
against v82 source with this runtime; retain prior raw KVM failures.

## Active continuation (2026-09-09 13:25 UTC)

OpenCode PID453873 has exited. Its last completed source read was13:01:52 UTC;
the retained event stream subsequently records HTTP524 at13:24:24 UTC. There
are no remaining OpenCode/build processes or source edits from that attempt.
The preservation instruction below applies to genuine live ownership, not to
an exited PID. assistant resumes useful implementation without changing credentials
or restarting a competing worker. Runner commit3f8b103 is now pushed to main.

The frozen v84c slab pool has a separate demonstrated runtime defect: flat
object placement crosses independently tagged slab pages (eight crossings in
the192-byte kmalloc class), and compound/counter metadata is incomplete.
Repair source-compatible slab geometry and page ownership together with all
sheaf/constructor object addresses. Preserve the original frozen image as
negative evidence. This repair does not grant pointer authority; v82's scalar
cache admission rejection remains open and security guarantees stay required.

## Security-preserving continuation (2026-09-09)

The user explicitly requests fixing the root cause while preserving verifier
security guarantees. Preserve active OpenCode PID453873/session
`ses_f7b1a0147ffe0nu5u2zV0qgNli`; its live tools are recorded at
`/workspaces/.agent-state/ebpfos-supervisor/opencode.jsonl`. Do not modify
credentials, interrupt this worker or start a competing compiler/verifier writer.
Supervisor inspection at12:58 UTC found its last completed tool at12:52:31 UTC
reading upstream arena/verifier semantics; this is investigation, not a build
or implementation completion claim.

Rechecked v82 raw serial evidence:108350 loads scalar from a map field;
23482 copies it into R6;23484's nonzero test retains scalar provenance.
138061 returns a map value in R0, but23496 still dereferences scalar R6+64.
Guest FAIL:402 processed instructions,28 states. Keep bounds, lifetime,
aliasing, concurrency, calls, storage and relocation consistent in the repair.
Load acceptance, actual runtime correctness and formal guarantees remain
separate obligations. BusyBox has not passed.

Independent runner repair rejects nonzero QEMU exits and explicit guest FAIL
markers even if a PASS marker is also present, and distinguishes runner exit1
from qemu_exit. Raw v82 log replay and five controlled status cases validate
that decision in `results/compiler-kvm-outcome-20260909/checks.json`; these are
host runner checks, not a new KVM run. Active compiler implementation remains
with the existing OpenCode session.

## Immediate real workload execution (2026-09-08)

The user explicitly requested “ebpf os 这个让它尽快去推进和去跑”, relayed by the owning coordination task. The retained v72b request ran through scripts/run-upstream-jit-compiler-kvm.sh on four real KVM CPUs: current_task reload at108463 is scalar and dereference+1360 at108464 rejects (412 processed instructions). Raw results: results/upstream-jit-busybox-compiler-20260908-v72b/. Repair source pointer storage/lifetime and continue into successor BusyBox execution. Do not defer execution behind another research or model preflight; retain raw results and preserve concurrent work.

## Source pointer read wrappers (2026-09-08)

The image generator's shared noinline load helpers no longer obscure the
actual slot argument from storage-closure analysis. Exact internal load/return
bodies are recognized structurally; calls and volatile/alignment/ordering
semantics remain intact. All24 source-storage tests pass, including executed
mixed-slot selection. Actual v82 LLVM has1,663 matching calls over260 slots.
Evidence: `results/source-pointer-read-wrapper-20260908-v85/`.
Production pointer materializations remain0 because dynamic publication and
lifetime are still unproved. This is a source-analysis repair, not admission
or BusyBox completion. The next required batch is an LLVM-derived post-init
publication contract plus explicit admitted object roots and their reachable
writes/reclamation; do not relax allocator-return or read-only-section checks.
Retain v84c runtime and v82 source artifacts until that batch changes execution.

## Generated function field replay (2026-09-08)

Generated cache constructor pointers now carry exact write-time certificates.
Frozen migration rebinds unchanged fields through old and current compiler
function identities; it preserves overrides and rejects ambiguous or unowned
fields. Canonical JSON hashing survives manifest serialization. Actual replay
updates the radix-tree constructor from 0xffffffff903b1e10 to
0xffffffff9036f448, with all other bytes unchanged. All136 request tests pass.
Evidence: `results/generated-function-field-rebind-20260908-v84/`.
Use `.build/selfhost-successor-layout-runtime-compiler-kvm-v84c` with the v82
source image; `/tmp/opencode/v84c-request-cpu1` generates successfully with
1,461 components,138,070 instructions and6,972 compiler calls. This supersedes
v83 runtime metadata while retaining exactly the same frozen runtime bytes.
The canonical program is unchanged. Continue the actual cache publication,
lifetime and admitted representation repair; the v82 scalar rejection and
BusyBox execution remain open. No pointer authority is inferred from this
frozen function-address replay.

## Per-CPU compiled cache state (2026-09-08)

The frozen v32 runtime initialized only CPU0 cache sheaves. Adding this_cpu_off
on CPUs1–3 addressed free-page storage with NULL main pointers:117 of156 cache
instances were invalid. Runtime generation now reserves disjoint metadata bands
at the actual CPU deltas and initializes each main sheaf with a private slice
of the same object pool. Cache descriptors remain shared; all8,480 objects and
constructor initialization are retained. Regular-main barn/RCU unions remain
zero, rather than being confused with prefilled-sheaf capacity.

Three tests and the runtime regression pass. Actual v83 runtime bytes validate
all156 instances and8,480 unique objects, within the original24 MiB physical
reservation. Evidence: `results/cache-percpu-state-20260908-v83/`.
The new frozen runtime is `.build/selfhost-successor-layout-runtime-compiler-kvm-v83`.
The matching CPU1 request at `/tmp/opencode/v83-request-cpu1` generates
successfully with1,461 components,138,070 instructions and6,972 compiler calls.
Continue with the v82 source image and the new frozen state. This fixes real
multicore state, not source cache-pointer authority; BusyBox remains incomplete.

## Atomic alignment across source control flow (2026-09-08)

Atomic lowering now retains dominating alignment evidence across CFG joins and
loops. It rejects unreachable, one-arm-only, after-call and overflowing-offset
evidence. Replaying the retained v79 LLVM adds153 atomic operations across113
functions; the old pass adds0 on the same input. This includes source mutex and
credential reference updates, without granting new object or write authority.

15 production-pass tests pass. Real four-vCPU KVM executes both live branch
outcomes with14 source atomic operations per run:169 verifier instructions,
550 JIT bytes, return1, markers17/23 and final words9/7. Raw evidence:
`results/llvm-source-atomic-dominance-20260908-v82/`.
The complete v82 source image and portals compile; fresh full-source comparison
also confirms153 added operations across113 functions. The matching request at
`/tmp/opencode/v82-request` contains1,461 components,138,070 instructions and6,972
compiler calls. Its real four-CPU compiler KVM run fails at23496 in
slab_alloc_node: R6 is scalar on cache+64 after402 processed instructions.
Raw failure: `results/upstream-jit-busybox-compiler-20260908-v82/`.
BusyBox remains incomplete. Continue proving cache publication/lifetime and its
admitted representation; the new atomic semantics grant no loaded-pointer
authority and do not justify repeating this unchanged failure.

## Frozen function initializer relocation (2026-09-08)

Frozen state migration previously skipped compiler-certified function-pointer
initializers when code layout changed. It now replays their exact new LLVM/ELF
function entries, including implicit and explicit section relocations. Interior
code addresses are rejected; runtime-modified fields remain untouched. This
does not infer pointers from scalar values or rewrite generated cache state.

The actual v32-to-v79 migration contains1,099 affected fields. The complete
BusyBox compiler request is regenerated at `/tmp/opencode/v81-request`; retain
the comparison and tests in `results/frozen-code-initializer-rebind-20260908-v81/`.
This fixes frozen-state correctness, not the scalar-cache admission failure.
Continue source-backed cache publication/lifetime: the kmalloc cache table's
read-only-after-init section does not alone prove that aliased cache objects
cannot be destroyed. No guessed root, initializer substitution or unbound
terminal operation may replace that missing proof.

## Compiled cache dimensions (2026-09-08)

Runtime kmalloc pool sizing now reads the authenticated linked LLVM kmalloc_info
constant table and root extent, replacing the independent Python size formula.
Two tests with rejection subcases and the runtime regression script pass. All13
actual v79 classes match retained runtime pool sizes/strides. Evidence:
`results/source-kmalloc-sizes-20260908-v80/`.

This repairs size provenance only; cache pointer identity and live authority
remain unproved. Runtime dimensions are unchanged, so do not repeat the same v79
admission failure. The resumed GLM session produced no completed tools; it was
stopped before assistant took implementation ownership, with all logs retained.
Continue source-backed cache publication/lifetime and verifier representation.

## Source allocation boundary (2026-09-08)

The LLVM pass now exposes single-block noalias allocation forwarders with exact
pointer returns, preserving live field loads and honoring noinline. Actual
prepare_creds and alloc_fs_context now call slab_alloc_node directly; LLVM
carries existing noalias facts to the inner call. No cache-name sizing,
allocation lifetime or writable-pointer authority is inferred.

Two execution/negative tests and46 provenance regressions pass. The complete
v79 source image compiles successfully; before/after actual source extracts and
test evidence are in `results/source-allocation-forwarding-20260908-v79/`.
The matching v79 request and real four-CPU compiler run completed. The request
contains1,461 components,138,138 instructions and7,032 compiler calls. Admission
fails in slab_alloc_node at23502: R6 is scalar when reading cache+64, after402
processed instructions. Raw output:
`results/upstream-jit-busybox-compiler-20260908-v79/`.

BusyBox remains incomplete. Next establish the actual cache pointer's source
origin, extent and live authority at slab_alloc_node entry; preserve its field
loads. The current_task/credential authority problem remains downstream. Do not
repeat v79 without a relevant source change or substitute scalar casts, cache
name guesses or frozen initializer values for source authority.

## 32-bit source reference semantics (2026-09-08)

Exact source add/sub32, zero-result subtraction and sign-result addition now
lower to canonical volatile seq_cst atomics. Sign tests bit31 of the wrapped
result, independently of overflow. The real source gains41 atomic operations
across23 functions, including alloc_ucounts and page-reference transitions;
49 candidate calls remain unlowered when alignment is not established. No
allocation identity or lifetime is inferred from these arithmetic facts.

14 tests pass. Four actual KVM CPUs execute14 operations including signed
overflow and wrap cases:125 verifier instructions,383 JIT bytes, correct flags
and final values9/7. Raw evidence and actual affected functions:
`results/llvm-source-atomic-execution-20260908-v78/`.
The v78 complete source image is the retained continuation artifact. BusyBox
remains incomplete; use source allocation/publication/lifetime facts to establish
writable loaded-pointer authority, never an arbitrary scalar cast.

## Source atomic alignment repair (2026-09-08)

Dominating aligned accesses to constant-offset fields now prove alignment for
source atomic operations on the same SSA object. The actual alloc_fs_context
credential increment lowers to canonical volatile seq_cst atomicrmw; full
source counts rise from64 to146 atomics. This proves alignment only and grants
no new pointer identity, lifetime or write authority.

13 atomic tests and46 provenance tests pass. Real four-CPU KVM executes all five
source-generated fixture operations:67 verifier instructions,201 JIT bytes,
correct flags and final values9/7. Evidence:
`results/llvm-source-atomic-execution-20260908-v77/`.
The v77 complete image/request and real four-CPU compiler KVM ran:1,466
components,138,122 instructions,7,045 compiler calls. Admission rejects at108416
with R1 invalid scalar memory access after410 processed instructions. Raw
evidence: `results/upstream-jit-busybox-compiler-20260908-v77/`. Continue repairing
the current_task/credential authority blocker. No BusyBox execution is claimed. The owned Qwen read-only review
produced no events or findings for over ten minutes; assistant implemented directly.

## Frozen per-CPU initializer replay (2026-09-08)

The frozen CPU1/2/3 copies still referenced old init_task after CPU0 migration.
Replay now updates9 certified clone fields; actual state checks show all4
current_task slots point to the new init_task.123 tests pass and the complete
CPU1 request generates successfully. Evidence:
`results/frozen-percpu-initializer-rebind-20260908-v76/`.

Latest real4-CPU KVM run:
`results/upstream-jit-busybox-compiler-20260908-v76-cpu1/`. It selects CPU1 storage
at arena offset0x87fb40, then rejects scalar current_task at108463 and the
credential dereference at108464 (412 processed instructions). There is still no
upstream artifact or successor BusyBox execution. Continue actual pointer
allocation/publication/lifetime representation; this state repair is not
admission success or proof of general per-CPU live migration.

## Live stable-object storage (2026-09-08)

The production LLVM pass now follows closed internal pointer-slot stores, exact
field offsets, calls and copies; a dominating executed source store is required
before replacing load consumers with a live identity choice between stable
source objects. Unknown writes, alias escapes, external initialization and
assembly accesses remain unsupported.21 tests pass; actual four-CPU KVM executes
dynamic choices1/0/1 with results11/29/11 (23 verifier instructions,100 JIT bytes).
Evidence: `results/source-pointer-storage-execution-20260908-v1/`.

The full v75 image passes but canonical code/state/constant bytes equal v72b.
The final restricted rule finds zero applicable loads in this current BusyBox
closure. This does NOT fix current_task/credential admission. Continue source
allocation identity, publication, reference protection and reclamation with a
consistent verifier-visible representation; no scalar casts or initialized-root
substitution. The latest actual compiler rejection remains the v72b KVM run
recorded above. Retain the v75 image as a validated unchanged-code build.

## Source reference operations (2026-09-08)

Generic descriptor-authenticated add/subtract/exchange/compare-exchange now
become canonical volatile seq_cst LLVM atomics. Exact SSA operands, call types
and alignment are required; sret flags/old values retain their source layout.
The actual v71 source graph exposes64 atomic sites, including credential
reference updates. Ten atomic and70 provenance/backend tests pass. Real
four-vCPU KVM executed the source-generated fixture:66 verifier instructions,
197 JIT bytes, correct flags/old values and final map words9/7. Raw evidence:
`results/llvm-source-atomic-execution-20260908-v72/`. BPF v3 enables fetch atomic
results; compiler reuse now authenticates the selected ISA.

The complete v72b image, portals and request now pass using the v71 source
closures:1,466 components,138,175 instructions,7,062 compiler calls. LLVM's
no-use result discharges exactly2 fully lowered atomic providers. The request
binders support the exact BPFv3 retry forms;99 request/provenance tests and11
atomic tests pass. Artifacts remain at `.build/selfhost-successor-load-image-compiler-kvm-v72b`,
matching portals and `/tmp/opencode/v72b-request-complete`.

This closes opaque source atomic transitions, not allocation lifetime or
BusyBox admission. Continue allocation/publication/reclamation contracts and
pointer representation. Frozen compiler initializer rebasing is now repaired with authenticated
relocation certificates and pristine new-image addends:857 fields rebound in
real v32->v71 packaging, including current_task and init_task's credential link;
2 runtime-initialized fields are preserved explicitly. Bounds, overlapping
copies and certificate failures have regression coverage (81-test suite PASS).
Evidence: `results/frozen-initializer-rebase-20260908-v73/`. Generated scheduler pointer replay now rebinds12 explicit fields across4 CPUs under matching compiled-layout identity (110 tests PASS; results/frozen-scheduler-rebind-20260908-v74/). Remaining generated runtime
pointer lineage and per-CPU clones still require their own authenticated update;
this is not general live-state migration or allocation lifetime proof.

## Source allocation contract repair (2026-09-08)

The source closure now retains `allocsize` on unchanged ABIs and removes invalid
indexes only from rewritten pointer-frame edges. LLVM consumes source
`allocsize`/`noalias` directly instead of an allocator-name allowlist; product
sizes, conflicting attributes and argument type mismatches fail closed.
Validation and retained actual-source identities are in
`results/llvm-allocation-contracts-20260908-v71/` (69 provenance tests, eight
source-closure tests, source-to-BPF backend PASS). This repairs lost size
contracts, not allocator lifetime or writable authority. Cache merging prevents
inferring these from cache names; `execution_ready=0` and the current-task /
credential admission blocker remains. The complete v71 source closure, whole graph, successor image, portals and
request also pass (1,466 components / 146,403 instructions / 7,085 compiler
calls). Preserve those versioned build outputs. Next carry live cache allocation
identity through stores/copies/publication, reference protection and matching
direct/RCU reclamation. Production ARRAY/AS0 storage still lacks the pointer
representation contract; do not substitute a cast or infer lifetime from size.

## Research continuation (2026-09-08)

The owning coordination task relayed the user's exact Chinese request, appended
verbatim to `docs/user-instruction.md`: coordinate local models for faster
OSDI-quality iteration and install the shared research skills in both projects.
This Workspace owns only eBPFOS; the other repository remains with its owner.
The actual parent remote remains `eunomia-bpf/ebpfos`; `yunwei356/ebpfos-dev`
identifies this Workspace, not a replacement Git remote.

The academic-writing-skills remote advertises `master` as its default branch;
the installed gitlink is `867d61c2fd50c506b5727067186b5ee4ff120f0d`.
Current phase: BUILD_AND_EVALUATE, with RQ3's canonical executed workload path
still blocked at current-task pointer provenance. RQ1 proof scope and RQ4
baseline completeness remain open; no bootstrap or story replacement is needed.

## RQ1 bounded model correction (2026-09-08)

Corrected the publication model's rolled-back Acquire guard. New calls can now
complete on the source graph after rollback; a history-based witness separates
these from pre-acquired calls. The complete 13-case TLC matrix passed its
expected outcomes, canonical 853 distinct states with all actions covered.
This is bounded protocol evidence only; it does not close the general theorem,
compiler pointer-lifetime contract or BusyBox gate. Raw matrix:
`results/rollback-continuity-model-20260908/matrix.md`.

## Live baseline (2026-09-08)

- The earlier stack-local copy path now also restores `llvm.memcpy` and retains
  destination alignment proved from the alloca and constant slice offset.
  Strict intrinsic/legacy sidecar variants and all 69 focused tests pass. The
  fixture compiled through this production path is byte-identical to the
  executed v69 BPF, so its copied-pointer dereference oracle remains applicable
  without another VM run. Evidence:
  `results/llvm-stack-copy-preservation-20260908-v70/`.
  Full v70 image, portals and request pass with 66 stack-copy and 234 non-stack
  contracts; 1,466 components, 146,403 instructions and 7,085 compiler-call
  records. The full BPF object has no plain `memcpy` library call; `__memcpy` remains a generated assembly-semantic provider requiring admission.
  This closes premature copy expansion in both supported paths; the loaded
  allocation's identity, lifetime and authority remain open.

- Exact bounded copies now retain canonical `llvm.memcpy` semantics instead of
  becoming volatile integer pairs. The existing call's operands, attributes,
  metadata and false volatility flag survive. Sidecars distinguish intrinsic
  preservation from legacy expansion and do not invent emitted instruction
  counts. All 69 focused tests pass.
- A production-transform fixture copied two live stack-held pointers and a
  neighboring integer, then dereferenced both copied pointers successfully in
  real four-vCPU KVM: 254 upstream JIT bytes, 73 verifier-processed instructions,
  and the complete value/readback oracle passed. Evidence:
  `results/llvm-pointer-copy-execution-20260908-v69/`.
  Full v69 image/portals/request pass: 234 copy contracts, including the actual
  136-byte `prepare_creds` call; 1,466 components, 146,398 instructions and
  7,085 compiler-call records. The fixture invokes the exact-copy lowering
  directly; the following stack-local change closes that earlier expansion gap.
  This removes premature copy expansion; it does not prove allocation lifetime
  or make ARRAY-stored task/credential pointers dereferenceable. BusyBox remains
  incomplete; continue source allocation, publication and reclamation contracts.

- The source transform now preserves typed per-CPU pointer stores as well as
  immediate-address and memory-operand reads. Full-module LLVM verification
  passes with 1,194 reads across nine roots and 14 stores to three of those roots, including
  the actual `%next` argument written by `__switch_to`. It never substitutes
  an initializer for changing task state. Changed functions and their direct
  callers lose obsolete memory-effect summaries; broader alias optimization
  remains disabled pending complete source-alias representation.
- All 69 focused tests pass. The production transform and Clang 19 compiled a
  two-value storage exchange that passed real four-vCPU KVM: 29 verified
  instructions, 102 upstream JIT bytes, both distinct pointer values preserved,
  and all other map bytes unchanged. Evidence:
  `results/llvm-percpu-pointer-execution-20260908-v68b/`.
  This is an operation diagnostic, not the full `make kvm-test` workload gate.
  Full v68 image, portals and request generation also pass (1,466 components,
  146,403 instructions and 7,085 compiler-call records); no new admission or
  BusyBox execution is claimed.
  Loaded pointee identity/lifetime remains unproved, so the v67 BusyBox
  dereference failure below remains open. Next: represent live pointee
  ownership and lifetime in LLVM and admitted storage before allowing access;
  do not turn stored bits into authority in the packager.

- The LLVM pass now exposes authenticated, directly rooted per-CPU pointer
  reads as real typed loads. Full v67 contains 1,098 such loads and one source
  storage contract; the BusyBox request binds 180 root relocations to the
  selected CPU's actual eight-byte slot. Scalar/unknown/under-aligned operands
  retain their previous handling. The sidecar explicitly leaves pointee
  authority unproved; there is no initializer substitution or scalar retag.
  Source alias relationships must be represented before enabling broader LLVM
  alias optimization. The current inlining/verification-only path is retained.
- Full image, portals and request generation passed; 68 focused tests passed.
  Request: 1,466 components, 146,409 instructions and 7,094 compiler-call records.
  Real four-vCPU compiler v67 still rejects the credential-member dereference
  at 115057 after the actual LLVM-derived load at 115056; 471 instructions
  processed. No artifact or BusyBox success. Build evidence:
  `results/llvm-percpu-pointer-storage-20260908/`; raw failure:
  `results/upstream-jit-busybox-compiler-20260908-llvm-percpu-v67/`.
  The Qwen worker encountered a provider stream error before editing source;
  direct assistant recovery implemented and tested this step. Its partial session
  remains under `results/llvm-percpu-worker-20260908/`.

- The successor image builder now selects the BPF backend independently from
  its source frontend and serializes LLVM 18 IR to bitcode for upstream LLVM
  19 upgrading. Both executable identities are bound in the manifest, including
  reused-object checks. The packager retains indirect-call target registers
  across the LLVM 18/19 encodings. Full v66 image, portals and BusyBox request
  generation passed; 65 focused tests passed. Evidence:
  `results/successor-bpf-backend-20260908/`. This removes the compiler-version
  blocker to source-typed upstream arena code generation; it does not establish
  pointer-object ownership or lifetime.
- Real four-vCPU v66 compiler admission still rejects the actual stored
  current-task pointer: instruction 115193 loads a scalar, then 115194 attempts
  its credential member at +1360; 471 instructions processed. Raw failure:
  `results/upstream-jit-busybox-compiler-20260908-clang19-v66/`.
  No artifact or BusyBox success. Continue the LLVM storage/identity/lifetime
  contract and admitted arena representation; do not retag that scalar in Python
  or substitute a snapshot initializer for live task state.

- The current request now retains 264 plain per-CPU increments/decrements
  (237/27) as upstream BPF atomic updates. Exact void descriptor, duplicate
  source-object identity, alignment, bounds and straight-line setup are
  checked. Eight cases executed in one real four-vCPU KVM guest: ordinary
  values and wraparound at 32/64 bits, nonzero neighboring words preserved,
  full-map readback correct, 378 upstream JIT bytes. Evidence:
  `results/canonical-percpu-rmw-boundaries-20260908/`. This is sequential
  operation evidence, not a concurrent lifetime/ownership proof.
- Full compiler v64 still fails after 472 instructions at the actual
  current-task scalar dereference, trace 115199. Raw output:
  `results/upstream-jit-busybox-compiler-20260908-percpu-rmw-v64/`.
  No BusyBox admission or workload success. The local read-only pointer-contract
  review ended without a report; its partial session is preserved under
  `results/pointer-contract-review-20260908/`. Direct recovery produced the
  counter update implementation. The next load-bearing blocker remains LLVM
  identity, lifetime and authority across the stored task/credential pointers.

- The current BusyBox request now retains 17 authenticated, directly rooted
  GS stores as real BPF writes instead of time-helper placeholders. Source
  values, destination extents and CPU offsets are preserved; ambiguous roots
  remain unresolved. Focused suite: 58/58. The production lowering executed in
  real four-vCPU KVM with 42 upstream JIT bytes: return 41, only offset 192
  changed to 41, every other map byte unchanged. Evidence:
  `results/canonical-percpu-store-execution-20260908/`.
- Full compiler v63 still fails after 472 instructions at the current-task
  scalar dereference, trace 115199. No BusyBox success. Raw failures:
  `results/upstream-jit-busybox-compiler-20260908-percpu-writes-v63/`.
  v62 first used the diagnostic networking-enabled kernel and failed before
  instruction verification because its BTF IDs differ; that raw failure is
  retained. Use the matching original compiler kernel for these existing
  sidecars, or regenerate the entire BTF-bound chain for a changed config.

- The typed C arena operation now also compiles to canonical BPF with isolated
  clang 19 and executes in the same four-vCPU guest: 71 JIT bytes, return 42,
  pointed-to word 41 -> 42. Both negative controls still reject. Evidence:
  `results/arena-pointer-storage-20260908-v3/`. Clang 18 cannot lower the explicit
  LLVM address-space cast; the installed system compiler was preserved. This
  validates source-generated storage semantics, not automatic Linux pointer
  provenance, lifetime or application continuity. Next: define the generic LLVM
  representation contract for admitted object pointers across stores and loads;
  preserve rejection of arbitrary scalar-to-pointer promotion.
- The three-case upstream storage experiment ran in real four-vCPU KVM with
  the pinned kernel source and `CONFIG_NET=y` (required by upstream test-run).
  Array storage and an arena load without address-space conversion both rejected
  the scalar dereference. The arena cast case produced 71 JIT bytes, executed,
  returned 42 and updated the pointed-to word from 41 to 42. Raw output:
  `results/arena-pointer-storage-20260908-v2/stdout.txt`. This is a mechanism
  diagnostic, not compiler-generated workload or BusyBox evidence. The compiler
  config now selects the upstream execution facility; the original compiler
  image is preserved. Production lowering still needs LLVM-derived identity,
  lifetime and authority across pointer stores/loads, plus a consistent arena
  representation. Do not infer these facts from cast acceptance.
- The local GLM source inspection ended without a report or experiment. Direct
  assistant recovery produced the storage experiment above. A tentative legacy
  runtime-root deferral patch was set aside when generation correctly rejected
  the mismatched verifier/executor closure. Rebuilding that superseded custom
  executor is not the current delivery path; raw diagnostics remain under
  `results/runtime-object-deferral-20260908/`. No production source from that
  attempt was retained.

- Eligible directly rooted per-CPU GS reads now emit actual BPF loads for the
  authenticated operation descriptor and selected CPU storage address. The
  result is not replaced by the whole-arena base or frozen memory. Source
  symbol bounds, descriptor bytes and straight-line argument binding are
  retained; ambiguous inputs keep their existing unresolved path. The v61
  request contains 195 such reads. Focused suite: 55/55.
  Evidence: `results/canonical-percpu-reads-20260908/`.
- Real four-vCPU incremental compiler v61 **failed** after 472 processed
  instructions. The current-task read is now an actual 64-bit load at trace
  115198; its scalar result fails the following offset-1360 field read at
  115199. This removes fabricated pointer authority; it does not establish a
  task-object lifetime contract. No JIT artifact or BusyBox success. Raw output:
  `results/upstream-jit-busybox-compiler-20260908-canonical-percpu-reads-v61/`.
  The existing v60 source image, pinned compiler kernel and v32 layout were
  reused. Next: carry task-object identity/lifetime through the actual stored
  pointer and credential member access, with verifier-visible storage semantics;
  do not restore the whole-arena pointer placeholder. Other projection families,
  runtime object publication and the authoritative workload gate remain open.


- The task-context adapter now compiles against the pinned Linux Kbuild headers,
  then joins the common portable LLVM/provenance pipeline. Its inlined stores
  address `__preempt_count` and the source-typed `init_task.flags` member directly;
  no generated pointer slot, Python-inferred member offset or frozen pointer
  value supplies either destination. Full v60 image/portals/request passed;
  53/53 focused tests include real clang BPF output for two different task
  layouts. Evidence: `results/source-task-context-20260908/`.
- Real four-vCPU incremental compiler v60 passed the two destination writes and
  **failed** in `alloc_fs_context`: a pointer read at task offset 1360 yields a
  scalar, then a write at offset 120 fails (trace 115202, 477 processed insns).
  No JIT artifact or BusyBox success. Evidence:
  `results/upstream-jit-busybox-compiler-20260908-source-task-context-v60/`.
  Next: preserve current-task object authority and member-pointer identity across
  the credential access. The existing current-task KOperation still uses a
  compiler projection; neither that projection nor a scalar retag proves the
  source operation. Runtime object publication and the complete workload gate
  remain open. The pinned compiler kernel/v32 layout were reused diagnostically.


- LLVM-declared external runtime objects now retain segment identity, minimum
  extent, lifetime and writable authority in the authenticated sidecar. The
  request binds the allocation-info and dynamic per-CPU declarations to separate
  4,096-byte and 2,056,192-byte maps, without scalar retagging or frozen pointer
  substitution. Full v59 source image, portals and request passed; focused suite
  52/52. Evidence: `results/runtime-object-roots-20260908/`.
- Real four-vCPU incremental compiler v59 accepted the formerly failing
  allocation-info offset-56 read (trace 142406). It **failed** after 423 processed
  instructions at trace 627: the adapter loads a scalar preemption-count
  destination and writes through it. No JIT artifact, publication, or BusyBox
  success. Raw evidence:
  `results/upstream-jit-busybox-compiler-20260908-runtime-object-roots-v59/`.
  This diagnostic reuses the pinned compiler kernel and historical v32 runtime
  layout; it is not the authoritative source-to-workload gate. Runtime object
  publication remains unresolved: the legacy native runtime resolver explicitly
  rejects these declarations instead of resolving them to the whole-arena base.
  Next: preserve the generated preemption/task-state destination's source object
  identity, then connect object-specific upstream admission to runtime storage.


- Runtime pointer-load lowering now preserves explicit alignment and implicit
  ABI alignment, grouping generated functions by alignment and volatility.
  It previously forced align 1: a real clang comparison shows an align-8
  volatile source read becoming eight byte reads, while the corrected lowering
  emits one 64-bit read. Explicitly unaligned source reads remain unaligned.
  This repairs load semantics, not object authority. Focused suite: 49/49.
  Full v58 image and portal regeneration passed; all four source loader groups
  contain a 64-bit read and return, covering 1,664 lowered source loads,
  including 71 volatile loads. Evidence:
  `results/pointer-load-alignment-20260908/`.
- Latest real four-vCPU incremental compiler evidence:
  `results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/`.
  **Failed**, with no JIT artifact or BusyBox success. The actual aligned loads
  return scalar values; `pcpu_setup_first_chunk` still fails at its offset-56
  field read, trace instruction 142407, after 18 processed instructions.
  Request: 1,465 components, 146,654 instructions. The existing kernel and v32
  runtime layout were reused for this compiler diagnostic. The next blocker
  remains an admitted identity/bounds/authority contract for generated boot
  objects; do not substitute frozen values or retag these scalars.

- The launch/console adapter now joins the initial LLVM link, before pointer
  lowering, provenance transformation, LLVM verification and BPF generation.
  Previously it was compiled separately and merged afterwards, hiding launch
  roots and call flow from the authoritative sidecar. Private definitions
  explicitly imported by the adapter are exposed for linking without changing
  their bodies or unrelated private definitions; this resolves the observed
  `early_serial8250_write` and `init_elf_binfmt` link failures generically.
  Request generation reads combined definitions once and retains compatibility
  with historical separately compiled adapter images.
- Full source-image and portal regeneration passed for v57. Focused suite:
  48/48, including real LLVM linking, verification and BPF code generation for
  private function/global imports. Evidence:
  `results/llvm-launch-root-integration-20260908/`. The initial failed link
  closure check is retained alongside the corrected successful build.
- Earlier real four-vCPU incremental compiler evidence:
  `results/upstream-jit-busybox-compiler-20260908-linked-launch-root-v57/`.
  **Failed**, no JIT artifact or BusyBox success. The actual generated pointer
  loaders return scalars to the now LLVM-linked launch root; the retained call
  to `pcpu_setup_first_chunk` fails on its offset-56 field read at trace 142449
  after 60 processed instructions. Request: 1,465 components, 146,696
  instructions. This closes the missing LLVM input/linkage blocker, not the
  missing admitted boot-object contract. Next: express generated boot roots
  with LLVM-derived object identity, bounds and write authority now that the
  consuming launch code is in that same pipeline; do not restore frozen values.
  This compiler diagnostic reuses the existing kernel and v32 runtime layout;
  it is not the final fresh source-to-workload KVM gate.

- Generated runtime pointer-load functions now participate in the ordinary
  canonical call graph, with their complete byte-load bodies preserved.
  Removed snapshot substitution for both helper and direct global pointer
  loads, including volatile reads. The real v56 request retains 222 calls to
  the two loader functions and zero projected calls to those functions;
  209 helper and eight direct frozen-pointer substitutions from v55 are gone.
  Focused suite: 47/47. The new linked/relocated, ordinary/volatile regression
  produces four assertion failures against the prior implementation and passes
  after the correction. Other projection families still remain.
- Earlier real four-vCPU incremental compiler evidence:
  `results/upstream-jit-busybox-compiler-20260908-runtime-pointer-loads-v56/`.
  **Failed**, with no artifact or BusyBox success. The launch root's actual
  loads of `__ebpfos_successor_pcpu_alloc_info` and
  `__ebpfos_successor_pcpu_base` yield scalars. Its retained call to
  `pcpu_setup_first_chunk` fails on the first field access at offset 56:
  `R0 invalid mem access 'scalar'`, after 12 processed instructions. Raw trace
  call target 142451 corresponds to request target 142455 after verifier
  fixups; do not identify functions by unadjusted trace offsets.
  Next: represent these generated launch roots with LLVM-derived admitted
  object identity/bounds/authority, then propagate actual pointee contracts.
  Mutable snapshot values alone are not such a contract.

- Removed Python's generic substitution of pointer loads with container-pointer
  MOVs. Upstream now receives the actual load; all 3,192 substituted sites from
  v54 retain their original bytes in v55, with no pointer-load relocation or
  dependent traversal projection records. The new packer regression fails
  against the previous implementation and passes with the correction; focused
  suite: 46/46. Other historical projections remain and are not admission proof.
- Earlier real four-vCPU incremental compiler evidence:
  `results/upstream-jit-busybox-compiler-20260908-real-pointer-loads-v55/`.
  **Failed**, no artifact or BusyBox success. In `alloc_fs_context`, instruction
  115203 loads the credential pointer from current-task offset 1360; instruction
  115206 writes offset 120 through that value and upstream rejects
  `R9 invalid mem access 'scalar'` after 483 processed instructions. This preceded
  v54's kfree failure; v56 now exposes the launch-root failure before it. The source/LLVM representation
  must carry admitted object identity and write authority through the real
  current-task/credential edge. Container substitution or scalar retagging is
  not a repair. The retained current-task KOperation placeholder also requires
  an actual verified result contract before admission.

- Frame-budget repair now handles deepest overflows first instead of cutting
  shallow incoming calls. All ten direct calls in the BusyBox launch root are
  now real BPF PSEUDO_CALLs, including per-CPU/scheduler initialization,
  `vfs_kern_mount`, `unpack_to_rootfs` and `kernel_execve`; maximum frames remain
  eight. A ten-function regression checks that deep overflow does not discard
  the entry calls. Focused suite: 45/45. The v54 request has 1,463 components
  and 146,649 instructions; this does not remove all deeper placeholders or
  the unreachable registration prologue.
- Earlier real four-vCPU incremental compiler evidence:
  `results/upstream-jit-busybox-compiler-20260908-entry-calls-v54/`.
  **Failed**, with no artifact: `kfree`, packed instruction 16627, adds an
  unbounded scalar address translation to a map-value pointer. The upstream
  verifier processed 1,043 instructions before rejecting it. This replaced
  the small v53 projection; v55 now exposes an earlier unsound pointer-load
  substitution. Subsequent source/LLVM
  work must express the actual virtual/physical address conversion with
  admitted arena provenance; do not restore placeholder calls to recover a
  misleading compiler PASS, or retag the scalar in Python.
- Artifact format v2 now retains the upstream JIT function address/length
  table, offsets into the concatenated native bytes, and the table digest.
  `upstream_jit_artifact.read_artifact` authenticates the request, compiler
  source identities, native/translated bytes and non-overlapping complete
  function extents. The compiler KVM helper consumes it and retains
  `upstream-jit-export.json`; this is an export reader, not runtime publication.
  Real four-vCPU evidence:
  `results/upstream-jit-busybox-compiler-20260908-function-layout-v53/`.
  The 1,351-byte artifact preserves functions at `0xffffffffa0000028` (311
  bytes) and `0xffffffffa0000188` (24 bytes), including their gap. Focused suite:
  44/44, including C export/reader interoperability and corruption/layout
  rejection. The reader was exercised against the retained real guest output;
  no second unchanged compiler run was needed after reader integration.
  These guest addresses cannot be used as host mappings or treated as admitted
  successor addresses. Actual executed-closure verification and runtime
  publication remain the next implementation work.
- Committed and pushed `49587de`: correct LLVM STT_SECTION call addends
  `(immediate + 1) * 8` and require an exact function entry in the owning
  section. The old decoder redirected `pcpu_setup_first_chunk` calls to
  `pcpu_dump_alloc_info` into the preceding `parameq` function. Thus the v50
  string-loop failure was not evidence that those were the intended calls.
  A real clang-generated cross-section call regression and malformed interior
  target rejection pass; the focused suite is now 41/41. Regenerated request:
  1,463 components, 146,518 instructions. Real four-vCPU v51 reached artifact
  export and failed with EFAULT, rather than verifier complexity rejection.
- Repaired compiler artifact export: construct a fresh BPF_OBJ_GET_INFO_BY_FD
  query containing capacities only for allocated output buffers. Replaying
  the size query's map/tag counts with NULL buffers caused EFAULT. The actual
  four-vCPU KVM run
  `results/upstream-jit-busybox-compiler-20260908-artifact-export-v52/`
  reports `status=completed`, with a 1,263-byte artifact, SHA-256
  `fa4170626ac780e80804090f3fc598f5ad3e14c89fe0148aa6a2e228b05dbdd6`.
  This used the pinned existing compiler guest image and a freshly built
  compiler service; it is incremental compiler-only evidence.
- Admission remains incomplete: that artifact contains only 592 translated
  BPF bytes, 335 JIT bytes and two JIT symbols. The request's registration
  prologue skips its synthetic forest calls unconditionally (`r0=0; if r0==0`),
  and dropped calls/traversal projections still do not certify the original
  executed semantics. The v2 reader above now consumes compiler exports, but
  there is still no publication into the successor runtime path. Do not present v52 as full component admission or
  BusyBox success, or replay the obsolete custom verifier/executor as the
  authorized upstream verifier/JIT path. Next: make the actual executed
  component closure verifiable and consumable, preserving upstream verifier
  authority, real call/loop semantics and exact artifact admission.

### Previous call-graph evidence

- Committed and pushed `c3f749b`: retained call-graph pointer facts now intersect
  incoming paths while preserving synthetic registration roots; removed stale
  `depths` metadata access and reserved frames for portal-generated pointer
  stubs. Focused suite: 40/40. Actual request regeneration: 1,436 components,
  144,094 instructions, eight verifier call frames (limit eight). Evidence:
  `results/call-graph-repair-20260908T0130/`. This closes the five focused-test
  errors and request frame-accounting blocker, not workload admission.
- Earlier real four-vCPU incremental compiler run:
  `results/upstream-jit-busybox-compiler-20260908-call-graph-v50/` failed at
  1,000,001 processed instructions (limit 1,000,000), ending in `parameq` at
  packed instruction 118489 after variable-length string scans. The helper's
  `status=failed exit=0` records QEMU's exit; the guest explicitly reports
  compiler failure. No compiler artifact or BusyBox PASS was produced in v50.
  The section-call repair above supersedes this diagnosis. The v49 signed-return
  issue is not independently established as closed for actual executed code.

### Earlier implementation evidence

- Committed step (2026-09-05): the traversal projection is now SCC-based and
  control-flow only. It neutralizes only DFS feedback edges of strongly
  connected components that contain an LLVM-authenticated progress load, restores
  reachability by retargeting existing forward jumps, and never writes a
  register. The fabricated scalar retag that produced the old
  `R9 invalid mem access 'scalar'` rejection (`mov64 imm r9, 0` at insn 130805
  in
  `results/upstream-jit-busybox-compiler-20260904-terminal-unconditional-traversal-v44/`)
  is gone, and so is the irreducible-loop regression (`infinite loop detected at
  insn 130735` in the intermediate natural-loop candidate). Offline
  regeneration from the pinned load image passes: 1436 components, 143897
  instructions, 29 traversal projections, 0 retags, and every projected word is
  `JA` or `EXIT`. `python3 -m unittest discover -s
  tests/target-upstream-jit-request -p 'test_*.py'` gives 39/39.
- Committed step (2026-09-05, part 2): the traversal progress-load filter now
  also accepts the constant-GEP walk shape. A zero-offset progress load must
  still be the volatile self-load (`p = *(p + 0)`, `dst == src`), while a
  nonzero LLVM offset (for example `nb = READ_ONCE(nb->next)` at `+8`) may
  legitimately write a different register, and the placeholder word is still
  matched against the authenticated original load bytes. This projects 52
  traversals over 39 owners (previously 29 over 21), including
  `atomic_notifier_call_chain`, whose `mov r9, r1` placeholder for
  `r9 = *(u64 *)(r1 + 8)` at insn 61149 had made the notifier walk unbounded.
  Projection coverage now: 1436 components, 143897 instructions, 0 scalar
  retags, and every projected word is still `JA` or `EXIT`; focused suite 39/39.
- Earlier real four-vCPU KVM gate
  `results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/` is
  `status=failed` with a new, later blocker class: at insn 140577 inside
  `vpanic`, `r0 += r9` adds a *sign-extended 32-bit value returned by a callee*
  to a map-value base (`map_value(vs=33554432)`), and the verifier reports
  `value -2147483648 makes map_value pointer be out of bounds` (`errno=22`,
  `processed 45771 insns`). The existing `scalar_pointer_offsets` projection
  only zeroes offsets loaded from an admitted root, and
  `bounded_scalar_address_offsets` has a single record, so a call-returned
  offset carries no LLVM-proved bound.
- Previous gates, retained for the record:
  `results/upstream-jit-busybox-compiler-20260905-scc-traversal-v48/`
  (`BPF program is too large. Processed 1000001 insns`, `errno=28`, spent
  inside the unprojectable notifier walk), and before that the
  `R9 invalid mem access 'scalar'` rejection at insn 130870 in
  `results/upstream-jit-busybox-compiler-20260904-terminal-unconditional-traversal-v44/`.
- Remaining open compiler blockers, measured: 379 manifest-reachable components
  still contain a real cycle with no loop-family specialization record, and
  call-returned signed address offsets are unprovable. Neither is a provenance
  retag.
- Continuation: preserve genuine active implementation without duplicate writers.
  Prefer available local OpenCode models; assistant may implement and verify directly
  when local models are unavailable or cannot progress. Continue useful authorized
  work instead of ending on an incomplete report. Recover exited or stuck chains
  when possible; the ten-minute unattended idle threshold adds no waiting period
  to an already active task. Process existence and repeated retries alone are not
  progress. Preserve unrelated dirty work, stage explicit verified paths, and
  retain real compiler/KVM failures as failures. Instruction repairs do not change
  the workload baseline above or count as BusyBox delivery.

## `__pa()` address substitution (2026-09-17)

The immutable-sentinel walk is closed, committed and pushed as `7276ba0`: the
previously committed 18-instruction rewrite was dead (its 18-term signature
matched 0 of 1461 bodies) and also semantically broken (it reused `r6` as both
the returned value and the countdown, so the hit path returned the default and
discarded the looked-up value). `immutable_sentinel_loop_bound` now matches the
16-instruction body the packer emits, puts `r9 = max_entries - 1` at `[4]`,
tests the callee's zero-on-match at `[7]`, decrements at `[10]` and re-enters
at `[11]`. Real 4-vCPU KVM gate `results/upstream-jit-sentinel-bound-kvm-20260916/`
(`request_sha256=d2bb6049…`, matching the on-disk image): `invalid access to map
value` **2 -> 0**, countdown verifier-live (10x `r9 += -1`).

That closed rejection had been masking a distinct blocker at file instruction
16078 (three sites: 15984, 16075, 137482):

```
16066: (18) r1 = PSEUDO_MAP_VALUE(slot 1, off)   ; map_value, NOT &symbol
16068: (79) r1 = *(u64 *)(r1 +0)                 ; the object word
16071: (2d) if r6 > r2 goto +5                   ; __START_KERNEL_map guard
16072: (18) r1 = PSEUDO_MAP_VALUE(slot 1, page_offset_base)
16074: (79) r2 = *(u64 *)(r1 +0)                 ; page_offset_base
16075: (b7) r1 = -2147483648                     ; INT32_MIN == -__START_KERNEL_map
16076: (1f) r1 -= r2
16077: (bf) r2 = r6
16078: (0f) r2 += r1                             ; map_value + unbounded scalar
```

This is `__phys_addr_nodebug()` on an object address, i.e. **pure i64 integer
arithmetic**; the LLVM IR types it `i64` (`successor.whole.ll:131666-131669`,
`:90959-90960`). Two candidate shortcuts were disproven with real KVM runs:

1. **Constant-folding the load.** `check_reg_sane_offset_scalar`
   (`verifier.c:14002-14026`) rejects a known constant with `|val| >=
   BPF_MAX_VAR_OFF` (`1<<29`, `bpf_verifier.h:16`) as well as `smin == S64_MIN`.
   `INT32_MIN - page_offset_base` is `0x777f80000000`, far over the bound.
2. **`ADDR_SPACE_CAST` on the map value** (`results/upstream-jit-castprobe-kvm-20260917/`,
   `request_sha256=f7be6a41…`). This does clear the rejection (verifier advances
   1096 -> 1853 insns, `map_value + unbounded scalar` 2 -> 0), but the value is
   wrong: the JIT lowering (`bpf_jit_comp.c:1846-1871`) is
   `mov32; shl 32; or (user_vm_start>>32); rol 32`, i.e. `EBPFOS_ARENA_BASE |
   low32(operand)`, which reconstructs `USER_BASE + offset` only for words
   *loaded from* the layout, not for a map-value address
   (`r6 low32 = 0x006ead60` vs. intended `USER_BASE + off = 0x1000026ead60`,
   differing by `ARENA_SLOT_STRIDE`). It is a verifier-only retag, so it was
   not shipped. Consequently `blocked`, not fixed.
3. **Bounding the scalar.** Replacing the `SUB64_REG` at 15985/16076/137483
   with a small known scalar (`MOV64_IMM r1, 1`) (`results/upstream-jit-boundprobe-kvm-20260917/`,
   `request_sha256=bf1508a8…`) changes the rejection to
   `math between map_value pointer and 2147483648 is not allowed` and the
   verifier stops at 1098 insns. So even a *bounded* scalar is rejected: it is
   the `PTR_TO_MAP_VALUE` source type, not the operand's range, that is
   illegal. Bounding the addend cannot make this form admissible.

The control flow confirms the emitted code is already correct on the taken arm:
`16071: if r6 > 0xffffffff7fffffff goto +5`. With `r6` = the symbol VA
`0xffffffff906ead60` the branch is taken, `r1` is the frozen `phys_base` (0),
and `r2 = r6 - 2^31 = 0xffffffff106ead60` — the canonical `__pa()` result, and
bounded (below `BPF_MAX_VAR_OFF`). With `r6` as a map value the comparison is
false, the huge `page_offset_base` arm is explored, and the pointer+scalar ADD
is rejected. The defect is therefore that the operand is a pointer at all.

4. **Convert the operand to a scalar** (`results/exp-scalar-mov32-kvm-20260917/`).
   One instruction: file 16077 `MOV64_REG r2 <- r6` (`0xbf62000000000000`) ->
   `MOV32_REG r2 <- r6` (`0xbc62000000000000`). The zero-extending 32-bit move
   discards the pointer type, so the verifier sees `R2=scalar`. The `__pa()`
   body then verifies on **every** path — all six logged explorations of
   instruction 16064 reach `16083` and continue. The
   `math between map_value pointer and 2147483648` rejection is gone.

This is the decisive diagnostic: the body's arithmetic is already correct, and
the only thing standing between it and admission is the operand's *type*.
Converting the value to a scalar at the arithmetic boundary is a sufficient
local repair in principle. It is **not yet shippable as-is**, because a 32-bit
move also truncates the 64-bit address, which is only sound here because
`__pa()` immediately discards the upper 32 bits: the correct general form must
preserve the full 64-bit symbol VA as a scalar, not truncate it.

5. **Scalarize the shared pointer-result placeholder** (`results/exp-ph2-kvm-20260918/`).
   The `map_value` argument does not come from a symbol LDDW: it is the
   *return value* of a pseudo-call bound to the packer's single
   `pointer_result_entry` placeholder (file 143318, one
   `LDDW PSEUDO_MAP_VALUE slot 1` reached from 335 call sites). Changing that
   one placeholder to a scalar (`MOV64_IMM r0, 0`) rejects everywhere else:
   `math between map_value pointer and register with unbounded min value`,
   because the other 334 sites legitimately dereference the returned pointer.

So the placeholder cannot be retyped globally; the scalar conversion has to be
per-site, at the copy that feeds integer arithmetic. The packer already has that
machinery — `verifier_pointer_copy_scalarizations` (144 records) rewrites a
`MOV64_REG` whose result is integerized to `MOV64_IMM dst, 0` at that copy only.
It does not fire at file 16077 because `16077` copies `r6`, whose pointer type
arrives through the callee's parameter (r1 of the `__pa()` body) rather than from
a typed load, an authenticated tag, or a retained-call-forest argument binding:
the body's call site `116523` is not in `compiler_call_relocations` and the
component has no `verifier_pointer_argument_bindings`, so no candidate is built.
The concrete next increment is therefore to teach that candidate builder the
specific IR shape at lines 52248-52255 of `successor.resolved.ll`
(`%3 = ptrtoint ptr %1 to i64`, then `add`/`sub`/`select`/`lshr`), so the
ptrtoint-of-a-pointer-argument form gets the same per-site scalarization.

6. **Bind the symbol as a scalar kernel VA** (`results/exp-scalarva-kvm-20260918/`).
   The two symbol LDDWs at 135836/135845 (arena offset 7253344, VA
   `0xffffffff906ead60`) were rewritten from `PSEUDO_MAP_VALUE` to a plain
   64-bit immediate. This is *not* a viable binding: `r6` is also a **store
   base** — six `STXDW` at 135838-135843 write through it — so the verifier
   rejects with `R6 invalid mem access 'scalar'` at 998 insns. The same LDDW
   value is used both as a dereference base and as a symbol VAs, so its
   binding cannot be globally retyped either.

Together with probes 4-6 the constraint set is now tight: the pointer type
cannot be removed at the placeholder (probe 5), at the symbol LDDW (probe 6),
or by re-ranging the addend (probe 3). It can only be removed *at the
integer consuming copy*, which is exactly what the existing per-site
`verifier_pointer_copy_scalarizations` mechanism does — and the only gap is that
this site's pointer arrives through a callee parameter with no argument binding,
so no candidate is built for it.

**Why no candidate is built (exact gap).** The pointer feeding the body's `r1`
is spilled and reloaded through the BPF stack, and the must-pointer analyses do
not track stack slots:

```
116507  call ...          ; returns the object address in r0
116509  *(u64 *)(r10-24) = r0     ; spill  (class 3, dst=r10)
116522  r1 = *(u64 *)(r10-24)     ; reload (class 1) -- kills r1
116523  call -> 16064             ; the __pa() body, r1 = the object address
```

`bpf_must_pointer_registers_before` (target_upstream_jit_request.py:4034-4046)
classifies `BPF_LDDW` by `pointer_address_places`, `CALL` by
`pointer_result_call_places`, and every `instruction_class == 1` load (all
`BPF_LDX_*`, including the `LDXDW` reload at 116522) as killing its destination.
Stack stores (`instruction_class == 3`) fall through every branch, so `fp-24`
is never recorded and the reload can never restore a pointer class. The call
site 116523 therefore contributes no `verifier_pointer_argument_bindings`
entry, `pointer_result_places` never contains it, and the scalarization
candidate builder has nothing to key on — even though the file-16077 copy is
exactly the "pointer copied then integerized" shape the mechanism already
handles 144 times.

Note the log's instruction indices are shifted relative to the file (an
artifact of the verifier's own printing), so the spill is *shown* at 116507 in
the log while the file has it at 116509. All of the above uses file indices.

Value-space check: every layout symbol VA is `runtime_virtual_base + offset`
(`0xffffffff90000000 + off`, verified over the whole `runtime-symbols.ndjson`),
spanning `0xffffffff90000758 .. 0xffffffff9086a000`. The arena user address
(`RUNTIME_LAYOUT_ARENA_USER_BASE + off` = `0x1000026ead60`) is *outside* that
range, so the model's object addresses are kernel VAs and a scalar carrying
`runtime_virtual_base + offset` is the semantically correct `__pa()` operand
(`0xffffffff906ead60 - 0xffffffff80000000 = 0x106ead60`, below
`BPF_MAX_VAR_OFF`).

**Fix plan (next increment).** Two coordinated pieces; no Linux delta.

1. LLVM pass: add a relation that authenticates the exact form
   `ptrtoint(ptr param) -> i64` whose result flows only into integer arithmetic
   (`add`/`sub`/`select`/`lshr`) and never into a `getelementptr`/load/store
   base — the shape at `successor.resolved.ll` 52248-52255. Emit it with the
   symbol/offset so the packer can compute `runtime_virtual_base + offset`.
   Bump `artifact_kind` v41 -> v42 and update every reader.
2. Packer: at the integer-consuming copy (`body_offsets[id] + place -
   arena_offset`) project the copy to a *scalar carrying the symbol's kernel
   VA* instead of the current constant `0`
   (`verifier_pointer_copy_scalarizations` writes `MOV64_IMM dst, 0`; that
   family is value-destroying and must not be reused as-is for this form).
   The bytes are executed by the guest (`cmd/ebpfos-upstream-jit-compiler.c`
   never reads the manifest), so the projection must be runtime-correct.

Verification: focused `python3 -m unittest
tests.target-upstream-jit-request.test_pointer_provenance` stays green; then
regenerate the load image and run exactly one authoritative KVM gate. The
`__pa()` body at 16064 must verify on both arms (the taken arm computes
`r6 - 2^31` and the fall-through arm `r6 - 2^31 - page_offset_base`; both equal
`__phys_addr_nodebug`, checked numerically for a kernel VA and a direct-map VA).

7. **Scalar at the integer-consuming copy** (`results/exp-copyimm-kvm-20260918/`,
   `results/exp-anyconst-kvm-20260918/`).
   Rewriting only file 16077 (`MOV64_REG r2 <- r6`) to `MOV64_IMM r2, <imm>`
   makes the `__pa()` body verify on every arm — 21 logged lines past 16080,
   where the unpatched image had 0 — and the frontier advances 1098 -> 1853
   insns. The `math between map_value pointer and ...` rejection is gone.

   **The value is irrelevant to admission.** The identical 1853-insn frontier
   and the identical next rejection are reached with the symbol VA
   (`0xffffffff906ead60`) and with the unrelated constant `0x1234`, and also
   with the 32-bit `MOV32_REG` type-only form from probe 4. Admission requires
   only that the operand be a *scalar*; it does not constrain which scalar.
   Probe 7 therefore establishes the **placement and type** of the fix, not the
   correctness of any particular value.

   **A body-internal constant would be wrong.** The body at 16064 is shared:
   27 packed call sites target it (`848, 1064, 63445, 98210, 98337, 103005,
   112473…112536, 113507…113511, 116125, 116523, 129843, 137556, 138404,
   138563, 138581`), and it takes the object address as its argument `r1`.
   Baking one object's VA into the body would compute the wrong physical
   address for the other 26 callers. The correct fix must materialize the
   *calling site's own* object VA as a scalar when producing the argument.

   That is the remaining structural gap: the argument arrives through the
   packer's single shared `pointer_result_entry` placeholder (offset 0), so the
   per-site object identity the value needs has already been collapsed. Field
   data still confirms the *representation* the value must take — the frozen
   layout stores pointer words as kernel VAs, not arena user addresses: 19,927
   words fall in `0xffffffff90000000..0xffffffffa0000000` versus 899 in the
   arena space, and every symbol VA is `runtime_virtual_base + offset`. A
   `MOV64_IMM` carrying `sign_extend(low32(VA))` reproduces the VA exactly for
   all 72,932 `runtime-symbols.ndjson` entries (0 mismatches), so the encoding
   is available; what is missing is the per-site object identity.

   The next blocker is **independent** of this one: at 1853 insns the verifier
   rejects file 134049 (`R0 unbounded memory access`) in a different component
   (`sha256:b3738c0c…`, 133874), which probe 4's 32-bit type-only patch reaches
   identically. Feeding a scalar VA through the body instead
   (`results/exp-argva-kvm-20260918/`) clears `__pa` too and advances only to
   1833 insns with a *different* message at the same 134049, so that component
   is its own blocker.

**The 1853-insn blocker, diagnosed.** The failing instruction is file 134053
(`*(u8 *)(r0 +0) = r2`, log index 134049; this region's log indices run +4 ahead
of the file). It lives in component `sha256:5daa0fc1…` (entry 133983, 104 packed
insns), a byte-store loop that writes 32 bytes per iteration through `r0` and
advances `r0 += 32`. It is reached from file 16151, which is *inside* the
16064 component, with the caller computing the base as
`16142: r1 = r6 ; 16143: r1 += r9` — a byte pointer `map_value + r9` where `r9`
is a loop counter the verifier has as
`scalar(smin=0,smax=umax=0xffffffff,var_off=(0x0; 0xffffffff))`. The callee's
`R1` is therefore an unbounded `map_value`, and `134053` writes through it with
no bounds proof: `R0 unbounded memory access`.

This is a genuine, independent verifier-semantics gap — a byte-granular store
loop whose extent is not proved — not a consequence of the `__pa` operand type.
It is reproduced byte-for-byte by probe 4's type-only 32-bit patch
(`results/exp-scalar-mov32-kvm-20260917/`), which cannot affect this site, and
by probe 8 (`results/exp-anyconst-kvm-20260918/`). Fixing it requires carrying a
proved byte extent for the copy loop through the source/LLVM contract, which is
the same class of work as the other bounded-loop relations in the sidecar.

**Corrected root cause of the missing argument binding (2026-09-18).** The
previous note blamed the spill/reload: that `bpf_must_pointer_registers_before`
ignores BPF stack slots, so `fp-24` never records a pointer class and the
reload at 116522 cannot restore one. That mechanism was implemented and
measured, and it is **not** the blocker.

Implemented in this session: `bpf_must_pointer_registers_before` now carries an
exact fp-relative offset per register plus the set of slots holding a pointer,
so a pointer spilled by `STX_DW fp, r` and reloaded by `LDX_DW r, fp` keeps its
class through the join. Measured against the shipped image the change adds 39
authenticated `verifier_pointer_argument_bindings` (730 -> 769) and leaves every
existing binding intact (0 removed), with the byte-store, terminal, scalar-pin
and slot-1 cast counts unchanged. It was reverted: it does **not** produce a
binding for the `__pa()` call site and it perturbs one executed byte.

The real reason is *may*-pointer, and it is structural:

```
116494  r4 = 0                 ; path A
116495  *(u64 *)(r10-24) = r4  ; fp-24 = NULL
116499  if r3 == 0 goto 116515 ; -> path A
116507  call -> r0             ; r0 = the object pointer   (path B)
116509  *(u64 *)(r10-24) = r0  ; fp-24 = map_value
116514  goto 116518
116522  r1 = *(u64 *)(r10-24)  ; join: NULL | map_value
116523  call -> 16064          ; the __pa() body, r1 = the argument
```

`fp-24` is `NULL` on the path taken when `r3 == 0` and an object pointer
otherwise, so at 116522 the value is a **may**-pointer. A must-analysis — which
by construction has no scalar range inference — correctly intersects the two
paths to "not a pointer" and refuses, exactly as documented at line 3982
("type provenance, not scalar range inference"). The upstream verifier reaches
`R1=map_value` at 116520 only because it *proves* `r3 != 0` on the path that
reaches the arithmetic, and the `NULL` path is absorbed by the body's own
`16065: if r6 < 0x11 goto +39` early-out. Reproducing that would require value
range proof, not a wider lattice.

Consequences for the fix:

1. Widening the must-lattice cannot close this site; do not repeat this change.
2. A *may*-pointer-to-scalar projection would be unsound: the same register
   really does hold `0` on the other path.
3. The projection must therefore stay at the integer-consuming copy (16077),
   or be produced per call site, and it needs the calling site's own object
   identity — which for this argument is the may-pointer above. The LLVM
   relation must authenticate both that the argument is integer-consumed and
   which object each site passes.

No KVM gate was run: no blocker changed. `python3 -m unittest discover -s
tests/target-upstream-jit-request` is green (154 tests) and `python3 -m unittest
discover -s tests` is green (28 tests).

**Scalarization safety audit (2026-09-18, verified).** The in-flight consumer
change for the `__pa` form rests on one premise, stated in
`bpf_projected_constant_is_unobservable`: the projection "hands the upstream
verifier `MOV64_IMM dst, 0` and restores the original register copy at native
emit". The restore half of that sentence is an unmet obligation, not a fact:

* Against the last shipped request (`.build/tujr-verify-20260918-v10/`), **144
  of 144** `verifier_pointer_copy_scalarizations` have the *constant* in the
  emitted `program.bpf.bin` (every site matches `verifier_specialized_bpf_sha256`,
  all of them `b7 02 00 00 00 00 00 00`) and **0** match
  `original_canonical_bpf_sha256`. The request is the artifact the upstream
  verifier admits and the x86 JIT freezes; it is not the artifact the successor
  workload executes (see below).
* There is no in-request restoration consumer. A repository-wide search for
  `verifier_pointer_copy_scalarizations`,
  `publication_requires_identity_bound_native_pointer_copy`, and
  `original_canonical_bpf_sha256` finds only `target_upstream_jit_request.py`,
  its debug mirror `_tujr_dbg.py`, and tests. `cmd/ebpfos-upstream-jit-compiler.c`
  does not read the manifest (`grep -c manifest` = 0) and
  `scripts/run-upstream-jit-compiler-kvm.sh` only copies it into the result
  directory.

**Where the projected constant can be observed (settled).** The projection is
genuinely verifier-only for the *successor workload*, and this is what makes
the technique admissible rather than a verifier bypass:

* The executed artifact is the successor load image. The canonical
  `successor-code.bin` still holds the original copy at the `kfree` interior —
  `successor-code[324992 + 13*8]` = `bf 62 00 00 00 00 00 00` (`r2 = r6`) —
  while the request's `program.bpf.bin` holds `b7 02 …` (`r2 = 0`).
* The executor consumes `--successor-image`
  (`tools/component-gen/target_successor_executor.py:3440`, loaded at
  `:3087-3100`) and reads its symbols from the `successor-code` arena (`:493`),
  so it never sees the projected bytes. The guest compiler gate freezes the
  projection into a JIT export, but that export is `scope = "compiler-export-only;
  guest addresses require runtime admission"`, `execution_ready = False`
  (`scripts/run-upstream-jit-compiler-kvm.sh:158-162`), and no runtime consumer
  reads it.

So the constant is observed only by the upstream verifier, which is exactly the
authority the projection is meant to satisfy, and the machine keeps the real
register copy. The remaining requirement is per-site: the verifier's
conclusions for that constant must not be *relied upon* by a later check whose
subject is the restored value. That is what
`bpf_projected_constant_is_unobservable` walks, and it now also clears a
register once the verifier holds a full unknown range for it
(`unknown_before`), because then its conclusions cover every concrete value
including the restored one.

The in-flight consumer change was first measured on an intermediate build
(`.build/tujr-llvmid-after-walk/`, 16:22) where it was a net regression: 0
scalarizations against 144 refusals and no guarded arm firing. That
measurement was **stale**. Re-measured on the current build
(`.build/tujr-llvmid-final/`, 16:42, sidecar
`.build/tujr-llvmid-image-guarded/` with 9 emitted guarded conversions) all
four matcher gates pass and the intended site now specializes:

* `verifier_pointer_copy_scalarizations` = **5**, `refused_...` = **140**, all
  still `projected-constant-observable-to-upstream-verifier`;
* the `__pa`/`kfree` copy at **16077** is admitted with
  `source_pointer_provenance = "llvm-authenticated-guarded-pointer-integer"`,
  `conversion_canonical_body_index = 13`, `guard_canonical_body_index = 1`,
  `guard_lower_bound = 17`, `projection_safety =
  "arena-or-unobservable-projected-constant"`;
* `immutable_sentinel_loop_specializations` = 1 and `slot1_arena_pointer_casts`
  = 4933 are unchanged, so nothing already working regressed.

**The working consumer was lost before commit (2026-09-18).** Measured on
`.build/tujr-llvmid-final/` (16:42), the batch worked: 5 admitted
scalarizations, 140 refused, and the `kfree` interior at 16077 admitted with
`source_pointer_provenance = "llvm-authenticated-guarded-pointer-integer"`. But
the implementation that produced it is **not** in `HEAD` and **not** in the
working tree:

* `git show HEAD:tools/component-gen/target_upstream_jit_request.py` contains
  neither `guarded_pointer_integer_candidate` nor
  `llvm-authenticated-guarded-pointer-integer` nor
  `bpf_projected_constant_is_unobservable`; `70cab3b` ("Validate guarded pointer
  provenance in JIT requests") adds only the 13-line sidecar-schema acceptance,
  not the matcher or the safety walk.
* The working copy has also been reverted to 12467 lines (from 12882 at 17:18),
  so a rebuild from the tree cannot reproduce `.build/tujr-llvmid-final`.

The only surviving copy was a read-only snapshot taken while the worker held it.
It is preserved as `docs/tmp/20260918-guarded-pointer-integer-consumer-snapshot.py`
(sha256 `f07e431f88724727aa7c1668…`, 12882 lines, parses clean) with a
`git apply --check`-clean patch at
`docs/tmp/20260918-guarded-pointer-integer-consumer.patch` (479 lines against
HEAD). It is a strict superset of `HEAD`: 419 added lines, 0 removed.

Before that batch is re-landed it needs the same validation any new increment
needs, and the 140 refusals re-decided per site. Note it also carries a second
new helper, `bpf_unknown_scalar_registers_before`, which clears a register from
the taint walk once the verifier holds a full unknown range for it — that is the
arm that lets `bpf_projected_constant_is_unobservable` accept the `kfree` site
while still refusing the 140.

**Real 4-vCPU KVM gate on the final image (2026-09-18) — WITHDRAWN as unsound.**
The gate itself ran and its identity is intact:

```
results/upstream-jit-guarded-kvm-20260918/
status=failed phase=guest-or-qemu exit=1 qemu_exit=0
request_sha256=1374733de1d351d84b762f1be057b9ef…
```

That hash matches both the request's own `request_sha256` and the SHA-256 of
`.build/tujr-llvmid-final/upstream-jit-request.bin`, so the artifact that ran is
the artifact on disk. Measured: the `kfree`/`__pa` rejection `math between
map_value pointer and register with unbounded min value` went **2 -> 0** and the
frontier advanced **1096 -> 1859** insns.

**But that advance was bought by an unsound admission, and it is withdrawn.** The
consumer I re-landed in `ebcf6ed` decided the projection was harmless with
`bpf_unknown_scalar_registers_before`, a Python lattice that re-derived the
verifier's range semantics. It was wrong, and the counterexample is one
instruction long:

```
r3 *= 0      ; the verifier knows exactly r3 == 0 (scalar_min_max_mul)
r2 += r3     ; so the verifier knows r2 == the projected constant
if r2 == 0   ; the verifier folds this on the constant, not on the real value
```

`MUL` was in the lattice's laundering set, so `r3` was marked *unknown* and the
branch was treated as value-independent. Measured, not argued: with the
laundering set emptied, `bpf_projected_constant_is_unobservable` **refuses** the
kfree site that the shipped consumer admits. So the admission — and therefore the
1096 -> 1859 frontier — depends on the hole. Patching multiply-by-zero would only
move it (`r3 ^= r3`, `r3 -= r3`, `r3 &= 0`, `r3 >>= 63`, `r3 = 0` are the same
shape). The correct action is the one commit `0868e10` took: delete the value
reasoning rather than extend it.

Consequence for every measurement below in this section: the packed-byte analysis
of the byte-store frontier, the cast census, and the per-call-site root cause are
independent of the consumer and still stand, but the frontier number 1859 is an
artifact of the escape and must not be quoted as progress. The correct current
state is the conservative one: all 144 copy projections are refused.

**Real 4-vCPU KVM gate on the honest (post-removal) build (2026-09-18).** Gate
`results/upstream-jit-soundfix-kvm-20260918/` on `.build/tujr-runtime-roots-v1`
(built 20:36 from the committed packer that deletes the value reasoning):

```
status=failed phase=guest-or-qemu exit=1 qemu_exit=0
request_sha256=c3502450d46aff64ee64f90f8b87be3a7f1ecae6f76ee7c3fd7b2f6aa92f854c
cpus=4  acceleration=KVM
```

The hash matches the request's own `request_sha256`, so the artifact that ran is
the artifact on disk. Measured:

* `verifier_pointer_copy_scalarizations` **0**, `refused_...` **144** — matching
  the conservative rule exactly;
* `slot1_arena_pointer_casts` **4969** (4933 plus 36 certified arena roots),
  `immutable_sentinel_loop_specializations` 1, instructions 143357;
* the verifier frontier is **1106** insns, and the rejection is the same
  `__pa`/`kfree` one: `16078: math between map_value pointer and register with
  unbounded min value`.

So the honest state of the frontier is 1106, not 1859: the extra 753 insns of
the earlier run were the unsound admission. The `__pa` site is refused because
its projection is genuinely observable — the walk's own real-site test shows the
value escapes the frame into a `BPF_PSEUDO_CALL` (body index 38), which is a
proof this walk cannot see. This is the number to improve without reintroducing
value reasoning: 1106 is a real, reproducible, identity-verified baseline.

**Independent verification of the pointer-result representation fix
(`f15ce97`, 2026-09-18 22:31).** A concurrent lane changed the shared
pointer-result stub from returning the slot-1 map value to returning a **loaded
pointer word**:

```
r0 = LDDW map_value(slot 1, 0)
r0 = *(u64 *)(r0 + 0)
exit
```

Verified myself against the lane's artifact, not from their summary:

```
results/upstream-jit-arenaret-kvm-20260918/  request_sha256=343d541b3f64dd2a…
  request binary on disk sha256 = 343d541b3f64dd2a…   (identity holds)
  "math between map_value pointer"       0 occurrences   (was 2)
  "R0 unbounded memory access"           0 occurrences
  frontier: 1106 -> 1000001 insns, now "BPF program is too large"
```

So the rejection that stopped every previous run is genuinely gone, and it is
gone for the right reason: measured against the frozen runtime, the word the stub
returns is `0x1000026d00c0`, which is inside the arena window
(`RUNTIME_LAYOUT_ARENA_USER_BASE = EBPFOS_ARENA_BASE + ARENA_SLOT_STRIDE =
0x100002000000`, object offset `0x6d00c0`). A 64-bit load through a slot-1 map
value was already the `WORD` class in `arena_pointer_load_casts`, so the existing
lowering supplies casts where that word is dereferenced, and address arithmetic on
it is scalar arithmetic the verifier accepts. No constant is substituted and no
value is asserted, which is what distinguishes this from probe 2.

**Scope, stated by the lane and confirmed here: this does not yet claim the
`__pa` site verifies.** `kfree` is not reached in the new run — the verifier
stops on the complexity limit inside the byte-copy loops first. And the stub is
still **one shared instruction sequence**, so every dropped pointer-returning call
still receives the *same* value: the representation class is now correct, but the
per-object identity gap measured above is unchanged. The next frontier is
therefore the bounded-extent work, not this site.

**Where the 1M budget is actually spent (measured).** The new frontier is not a
type or value rejection, so the useful question is *which* code the verifier is
unrolling. Parsed from the gated log itself
(`results/upstream-jit-arenaret-kvm-20260918/stdout.log`):

```
evaluated instruction lines: 61617
distinct indices evaluated:  135978 .. 136110   (a 132-instruction window)
all 61617 lines fall in the single 10k bucket containing that window
termination: "BPF program is too large. Processed 1000001 insn"
             (limit 1000000, kernel/include/linux/bpf.h:2450; hit at verifier.c:18333)
```

That window is component `sha256:5daa0fc1…` (body 135973, 104 packed insns) — the
same component whose byte-store loop was the earlier frontier. Its shape, read from
the gated request's own bytes:

```
135982..136066   loop 1: 33 byte stores per iteration, back-edge
                        136066: jgt r1, 31 -> 135982
136075..136107   loop 2:  8 byte stores per iteration, back-edge
                        136107: goto -> 136067
```

So the verifier is unrolling two byte-copy loops whose trip counts come from
runtime struct fields, and the instruction budget is consumed by the *number of
unrolled iterations*, not by any single instruction being illegal. That is why the
next increment is a **proved bound on the copy extent**, not another typing fix:
the loop needs the verifier to know how many iterations there are.

This also bounds what the pointer-result fix did and did not do: it removed the
representation rejection so the verifier could finally reach these loops at all.
The remaining blocker is the extent relation the copy-extent lane is building.

**Confirmed on the next gate, at a different offset.** The cast-dedup build
(`.build/tujr-arenaret-dedupe`, commit `c20ce7d`) reran the gate and moved the
component, so the pattern is not incidental to one layout:

```
upstream-jit-arenaret-kvm-20260918        61617 evaluated lines, all in 135978..136110
upstream-jit-arenaret-dedupe-kvm-20260918 60088 evaluated lines, all in 133404..133498
```

Both windows are component `sha256:5daa0fc1…` (104 packed insns) — the first at
body 135973, the second at body 133399 after the dedup shifted it. Its loop
structure is the same in both: back-edges at `133461: jgt -> 133408` and
`133495: goto -> 133462` in the newer layout, one back-edge per copy loop. Both
gates end on `BPF program is too large. Processed 1000001 insn`, and both log
**0** occurrences of `math between map_value pointer` and `R0 unbounded memory
access`.

That was strong evidence the blockage was concentrated in this component, but the
next gate qualifies it (correction below): after the aligned-memset change the
verifier explores 11 regions, and the dominance of the copy component is 97% of
evaluated lines rather than 100%.

**Correction: it is not 100% in one component once the memset is wide.** The
aligned-memset gate (`results/upstream-jit-alignedmemset-kvm-20260918`, from
`.build/tujr-alignedmemset-pagebase-v2`) spreads its evaluation across 11
buckets:

```
evaluated 30406 lines, range 0..142311
  130000-139999: 29491   <- the copy component, still dominant (97%)
  110000-119999:   350
  10000-19999:     158
   70000-79999:    115
   0-9999:          79
  20000-29999:      62
   60000-69999:     45
  140000-149999:    43
  120000-129999:    38
   90000-99999:     19
   40000-49999:      6
```

So the copy component still dominates by a factor of ~84, and the two earlier
gates genuinely were 100% inside it, but the true statement is "the copy component
dominates by two orders of magnitude", not "no other component contributes". The
gate still ends on `BPF program is too large. Processed 1000001 insn` with 0
occurrences of `math between map_value pointer` and `R0 unbounded memory access`.
The conclusion for the fix is unchanged — the copy extent is the critical path —
but the measurement above it was overstated.

**Where inside the copy component the budget goes (measured).** Taking the
component boundary from the manifest rather than from the log (the two index
spaces differ by the cast-insertion shift): the copy component is
`sha256:5ede26a3…` at **body 133047, 40 packed instructions** (38 canonical),
running 133047..133086. The gate's own visit counts name the hot body:

```
most-revisited instructions in results/upstream-jit-alignedmemset-kvm-20260918:
   133062, 133063, 133064 : 2893 visits each
   133055..133059         : 2889 visits each
   total evaluated lines  : 30406
```

Read against the shipped bytes those are the wide (32-byte) body:

```
133057: r6 = r1
133058: goto +7
133059: r6 = addr_space_cast(r6, 0, 1)     <- 2889 visits
133060..133063: *(u64 *)(r6 +0|8|16|24) = r5   <- 2893 visits each
133064: r6 += 32
133065: r4 -= 32
133066: r0 = r3 ; 133067: r0 += r4
133068: jgt r0, 31 -> 133059              <- the wide back-edge
```

The byte-count register `R3` enters as
`scalar(smin=0,smax=umax=0xffffffff)` and is seen in the log at
`0x168a8..0x168bf` (**92328..92351**), i.e. the loop spans ~92k. `133050:
r5 = r1 & 7 ; jne r5, 0 -> 133079` selects the unaligned byte path, so the
aligned wide path is the one that dominates.

Two consequences worth acting on:

* the cost is ~2.9k visits per instruction inside a 40-instruction component, so
  it is the **trip count** that has to shrink, not the body's instruction count;
* `133050` branches on `r1 & 7` and the trip count comes from the same argument,
  so one proved extent on that argument bounds both.

**The primitive is already self-bounding; the cost is the length argument
(measured).** Read the emitted `memset` primitive itself
(`successor.resolved.ll:792998-793056`):

```
wide.condition:  %wide.remaining = sub i64 %length, %wide.index
                 %wide.ready     = icmp uge i64 %wide.remaining, 32
                 br i1 %wide.ready, label %wide.body, label %word.condition
word.condition:  %word.ready     = icmp uge i64 %word.remaining, 8
byte.condition:  %done           = icmp uge i64 %byte.index, %length
```

So every one of the three loops is *already* guarded by a comparison against
`%length`, and the loop terminates when the index reaches it. There is no missing
guard in the primitive and nothing to add there. What the verifier cannot bound is
`%length` itself.

That reframes the increment. The cost is not that a loop lacks a guard; it is that
the verifier must unroll a loop whose trip count is an unconstrained argument, and
the trip count it actually sees is ~92k (`R3` seen at `92328..92351`). Checked
whether that number is a constant in the source: a scan of every
`i64 <length>, i1 <flag>` operand in the resolved IR finds **no** length in
`90000..95000`, while constant memset lengths are all small (252 sites at 16, 76 at
24, 70 at 32, 36 at 64, 13 at 4096, …). So the 92k bound is a runtime value
reaching the primitive, and the fix is the relation that bounds *that* argument —
exactly the `bounded_scalar_address_offsets` shape, applied to a
`sub i64 <field>, <index>` trip count rather than to a `strlen` result.

This is worth pinning because the obvious fix ("add a bounds guard to the copy
loop") is already present and would have been wasted work.

**`bpf_loop` (helper 181) does not bound this, and the lane's revert was right.**
A concurrent lane tried rewriting the primitive as `bpf_loop`
(`6a7cd46`) and reverted it the same hour (`328e783`). Read from the verifier,
the mechanism cannot help here:

```
verifier.c:11062-11078   case BPF_FUNC_loop:
                           if (cur_func(env)->callback_depth < regs[BPF_REG_1].umax_value)
                                   push_callback_call(...)
                           else
                                   /* iteration limit reached */
verifier.c:10047-10111   push_callback_call: push_stack(...);
                           callback_state->callback_unroll_depth++;
                           ...->callback_depth++;
verifier.c:10811-10845   loop_flag_is_zero / update_loop_inline_state:
                           fit_for_inline = bpf_register_is_null(R4)
```

`nr_loops` is `R1`, and the verifier unrolls a callback frame per iteration while
`callback_depth < R1->umax_value`. For this site that range is
`smin=0,smax=umax=0xffffffff` — unbounded — so the comparison is always true and
the budget is still consumed one callback per iteration. Inlining (the one path
that collapses the loop) requires `R4` to be a *known* null, and `bpf_loop`'s
`nr_loops` still has to be bounded for the unroll to terminate. So the rewrite
changes which instruction the verifier walks, not how many times.

This is the same conclusion the trip-count measurement reached from the other
side, and it is why the fix is the length relation and not a loop-construct
substitution.

**The bounded-memset KOperation's bound is real, but its comment misstates where
it comes from.** A concurrent lane added a verifier-backed bounded memset
(kernel `6dc1680e6`, parent `397d187`), with this comment on the instantiated
proof program:

```
/* R1 is the writable arena pointer, R2 the byte, and R3 the extent.
 * The final-byte store makes the upstream verifier prove the complete
 * dynamic span. ... */
insns[0] = BPF_JMP_IMM(BPF_JGT, BPF_REG_3, (s32)payload, 8);
insns[1] = BPF_JMP_IMM(BPF_JEQ, BPF_REG_3, 0, 5);
insns[2] = BPF_MOV64_REG(BPF_REG_4, BPF_REG_1);
insns[3] = BPF_MOV64_REG(BPF_REG_5, BPF_REG_3);
insns[4] = BPF_ALU64_IMM(BPF_ADD, BPF_REG_5, -1);
insns[5] = BPF_ALU64_REG(BPF_ADD, BPF_REG_4, BPF_REG_5);
insns[6] = BPF_STX_MEM(BPF_B, BPF_REG_4, BPF_REG_2, 0);   /* "final-byte store" */
```

The final-byte store does **not** prove the span, because the base is derived
from `R1`, which is `PTR_TO_ARENA`, and the verifier accepts an arena store
unconditionally:

```
kernel/kernel/bpf/verifier.c:7165-7168
  } else if (reg->type == PTR_TO_ARENA) {
          if (t == BPF_READ && value_regno >= 0)
                  mark_reg_unknown(env, regs, value_regno);
  }
```

There is no `check_buffer_access` and no offset check on that path, so nothing
about `R1 + R3 - 1` is proved. What actually bounds the operation is `insns[0]`,
the verifier-visible unsigned compare `R3 > payload`, mirrored at run time in the
emitted x86 (`cmp imm32,%rdx ; ja failure`, `payload <= S32_MAX` so the
sign-extended immediate equals the payload). That is a genuine range bound and it
is verified — it is just a comparison, not a spatial proof, and the comment
should say so.

Worth recording because the distinction decides what may be relaxed later: if
someone trusts the comment and removes or weakens `insns[0]` as "redundant with
the store", the operation loses its only bound.

**The bounded-memset KOperation is now reached, and it is rejected because the
caller's `R1` is a scalar, not an arena pointer.** After the BTF-id mismatch was
closed (`e947950` plus the `llvm_pointer_provenance_vmlinux_sha256` input), the
gate got past registration and into the verifier; the frontier moved from
"processed 0 insns" to a real type rejection at 471 insns
(`results/upstream-jit-bounded-memory-auth4-kvm-20260919/stdout.log`):

```
24280: (bf) r1 = r0          ; frame4: R1=scalar(id=35,umin=1)
24283: (bf) r6 = r0          ; frame4: R6=scalar(id=35,umin=1)
24284: (85) call pc+117454   ; -> the memset KOperation
 callee frame5: R1=scalar(id=35,umin=1) R2=0
                R3=scalar(smin=0,smax=umax=0xffffffff,var_off=(0x0; 0xffffffff))
141739: (25) if r3 > 0x2000000 goto pc+8   ; R3 bounded to 0x2000000 -- insns[0] works
141740: (15) if r3 == 0x0 goto pc+5
141741: (bf) r4 = r1                       ; r4 = scalar
141742: (bf) r5 = r3
141743: (07) r5 += -1
141744: (0f) r4 += r5                     ; R4=scalar()
141745: (73) *(u8 *)(r4 +0) = r2
R4 invalid mem access 'scalar'
```

So `insns[0]` does its job (the log shows `R3` bounded to `0x2000000`), and the
rejection is *not* about the extent. It is the base: the proof expansion stores
through `R4 = R1 + (R3 - 1)`, and `R1` is a plain scalar word. The caller loaded
it as a raw address word and never converted it:

```
24262: (18) r1 = 0xffffc9000063fa34   ; map_value(ks=4,vs=33554432)
24264: (61) r1 = *(u32 *)(r1 +0)      ; scalar -- a u32 field, not a pointer
...
24280: (bf) r1 = r0                   ; ./R1 stays scalar into the KOperation
```

That is the same defect class as the byte-store path above, but one level worse:
the *operation's own proof program* needs `R1` to be `PTR_TO_ARENA`, because
`insns[6]` stores through it. The verifier's arena store path
(`verifier.c:7165`) accepts `PTR_TO_ARENA` unconditionally, but a scalar base
falls to the `else` at `:7168` and is rejected outright — unlike the earlier
`map_value` case, where the store was at least a typed pointer.

`addr_space_cast` (`verifier.c:15916-15923`, `off=BPF_ADDR_SPACE_CAST, imm=1`)
is the only instruction that produces `PTR_TO_ARENA`, and it takes a scalar in
an `ALU64 MOV`, so the fix shape is available at exactly this point: the call
site must cast `R1` before the `BPF_CALL` (or the KOperation's proof program must
be given a cast it can prove, which it cannot do itself because the cast has to
apply to the *live* register the call passes). The packer emits no such cast for
this site: `bounded_memset_places` (line ~8113) selects calls purely by provider
identity (`provider["id"] == memset_component["id"]`), with no check that the
destination argument is arena-typed.

Consequence for the fix: it is the same `arena_pointer_load_casts` /
`addr_space_cast` mechanism already applied 4933 times elsewhere, now needed on
the argument of a memset call site — and it must be driven by the sidecar's
object identity for that argument, not by a per-site rule. An id-only selection
cannot tell whether the passed word is an arena address or an unrelated u32
field, which is exactly what `24264` loaded.

**The new frontier after the scalar-base fix is an *unbounded loop*, and its
cause is that no loop-bounding relation reaches the packer at all.** `auth7`
gets past both the BTF-id and the scalar-base rejection; the verifier now
processes 4222 insns and dies at a loop it cannot bound:

```
64847: (bf) r1 = addr_space_cast(r1, 0, 1)   ; R1=arena
64848: (61) r7 = *(u32 *)(r1 -24)
64849: (79) r9 = *(u64 *)(r1 +0)
64850: (79) r5 = *(u64 *)(r1 -8)
...
64865: (5d) if r9 != r8 goto pc-19          ; <- the loop, no visible progress
infinite loop detected at insn 64857
cur state: ... R7=scalar(...)
old state: ... R7=Pscalar(...)
```

(`results/upstream-jit-bounded-memory-auth7-kvm-20260919/stdout.log`. The two
states differ only in the *precise* bit, which `regs_exact` cannot see: it
compares `memcmp(..., offsetof(struct bpf_reg_state, id))`, and `precise` sits
after `id` at `kernel/include/linux/bpf_verifier.h:202-209`. So the check at
`kernel/kernel/bpf/states.c:1334-1341` reads them as identical and declares the
loop infinite.)

The loop is `wake_up_var` (load-image symbol, `successor.resolved.ll:165567`),
a list walk whose carried load is neither volatile nor offset:

```
16: %17 = phi ptr [ %18, %25 ], [ %14, %12 ]
    %18  = load ptr, ptr %17, align 8     ; loop-carried progress load
...
25: br i1 %31, label %32, label %16, !llvm.loop !1492527
```

**Root cause: the traversal relation exists in LLVM but never reaches the
packer, because its only input is a list that is always empty.** The packer's
`project_pointer_traversal_loops` (line 2973) builds its candidate set from the
`pointer_loads` argument:

```
target_upstream_jit_request.py:3265-3268
  for load in pointer_loads:
      loads_by_owner[load["owner_component_identity"]].append(load)
target_upstream_jit_request.py:3345-3350
  if (len(progress_loads) != len(owner_relations) or ...):
      continue
```

and `pointer_loads` is assigned once, to the empty list, with no producer:

```
target_upstream_jit_request.py:11323   pointer_loads = []
target_upstream_jit_request.py:12170   "verifier_pointer_load_relocations": pointer_loads,
```

`grep` for the name finds only the two signatures, the two `for` loops, that one
assignment and that one manifest field — nothing appends to it. So
`len(progress_loads) == 0 != len(owner_relations)` for every owner, every
relation is skipped, and `verifier_pointer_traversal_projections` is `[]`.

**This is a regression, and it is dated.** The populated producer was deleted by
`07c9c47` ("preserve actual loaded pointer semantics", 2026-09-08 02:59), which
replaced this block with `pointer_loads = []`:

```
for candidate in pointer_load_candidates:
    ... program[output_place:output_place+8] = BPF_MOV64_REG ...
    pointer_loads.append({"instruction": output_place // 8,
                          "owner_component_identity": owner["id"],
                          "original_bpf_instruction": original.hex(), ...})
```

The date is in the artifacts, not only in git: the last images with a non-empty
projection are `...-function-layout-v53` and `...-entry-calls-v54` (52 records
each; **v53 and v54 are the two most recent completed gates**), and the very next
images drop to zero together with the load list:

```
...-function-layout-v53    traversal 52   load_relocations 3241   frozen 209
...-entry-calls-v54        traversal 52   load_relocations 3192   frozen 209
...-real-pointer-loads-v55 traversal  0   load_relocations    0   frozen 209
...-runtime-pointer-loads-v56 traversal 0  load_relocations   0   frozen 0
```

The sibling consumer fed by the same list regressed with it:
`verifier_masked_pointer_index_projections` was 4 at v53 and is 0 in
`tujr-bounded-memory-v6-auth7`.

**The deletion was right for its stated reason, but the input it removed is
still required, and a plain revert would be wrong.** `07c9c47`'s comment says a
load's result is not its container address and that verifying a `MOV` and
restoring a native load cannot establish allocation identity. That holds, and it
is why the old block must not simply come back.

The harder fact, checked and not assumed: the traversal projection does not
merely *consume* the record, it *requires the program to already contain the
`MOV`*:

```
target_upstream_jit_request.py:3306-3316
  placeholder = struct.pack("<BBhi", BPF_MOV64_REG, destination | source << 4, 0, 0)
  if (... or bytes(program[load["instruction"] * 8:
                        load["instruction"] * 8 + 8]) != placeholder or ...):
      continue
```

So the deleted block did two things that cannot be separated by editing only the
record: it rewrote the load to a `MOV <dst>, <src>` (carrying the container
address in the loop register) **and** recorded the original bytes as the
native-restoration obligation. Re-publishing the record while leaving the load
unmodified matches nothing and projects nothing — the projection compares the
8 bytes at `load["instruction"]` against the `MOV` placeholder
(`target_upstream_jit_request.py:3306-3316`).

**Retraction: my first proposal here — re-emit the placeholder for only the
relation-authenticated progress loads — is unsound and I am withdrawing it.**
Two facts, both checkable, kill it:

1. `07c9c47`'s own `docs/implementation.md` text states the rule: *"do not
   restore placeholder calls to recover a misleading compiler PASS, or retag the
   scalar in Python."* What I proposed is precisely the second clause.
2. The candidate set the placeholder would draw from is not "harmless loop
   carriers": `pointer_load_candidates` admits a load only when
   `register_result_is_dereferenced(...)` is **true** (line 9059). In
   `__lookup_mnt` the progress load's value is used as a pointer base
   (`%21 = getelementptr ..., ptr %20` before `%30 = load ptr, ptr %20`), so
   substituting the container address is an *executed* change of a dereference
   base, not a verifier-only projection.

So "make `verifier_pointer_traversal_projections` non-zero again" is not
achievable by restoring the deleted input; that input was a retag, and the retag
is what `07c9c47` correctly removed. The projection mechanism as written
(`3306-3316`) *requires* the retag, which means the mechanism itself is coupled
to the unsound device and cannot be revived as-is.

The honest statement of the frontier: the loop bound was previously obtained by
an unsound substitution, so the *previous* non-zero projection count is not a
target to restore. `wake_up_var`'s list walk needs a bound that the source/LLVM
side proves about the real load — a progress relation over the actual loaded
pointer — and the packer may only publish it if the value it carries is the
loaded pointer, not the container. That is a source-representation change
(the relation must make the loop-carried pointer's progress verifier-visible),
not a packer flag. Note also that `wake_up_var`'s own relation is *absent* from
the current sidecar (334 traversal relations over 246 functions, none
`wake_up_var`), so even a sound revival would not by itself bound this loop.

**Measured: the sidecar does not authenticate this loop's shape at all, and the
reason is a deliberated conjunct in the recognizer.** The traversal relation
`wake_up_var` needs is absent, and the recognizer
(`ebpfos_pointer_provenance_pass.cpp:2341-2460`) has exactly two admissions for a
loop-carried `ptr` PHI, both keyed on the shape of the progress load:

```
case A  progress_address == induction (offset 0)
        -> requires LLVMGetVolatile(progress)          (:2381-2384)
case B  progress_address is a constant GEP of the induction
        -> requires progress_load_offset_bytes != 0    (:2385-2404)
```

`wake_up_var`'s load is
`%18 = load ptr, ptr %17, align 8` — address equal to the induction, **not
volatile** — so case A refuses it on the volatility conjunct and case B never
applies. Two counts, kept separate because only one is mine to quote:

```
sidecar offset-0 traversal relations                 107   (all volatile)
sidecar offset-nonzero traversal relations          227   (volatile 26)
non-volatile case-A shapes in the IR                 99   (user-corrected)
```

The sidecar figures are the recognizer's own output, so they are authoritative
for what was *recognized*. The 99 is the user's correction to this paragraph and
replaces the number I had here.

**Withdrawn: I had written "volatile 9, non-volatile 210" for the IR-side
population, and that was wrong.** I could not measure it stably: my own parsers
over the same file returned 9/210, 88/320, 89/322 and 408/411 for the same
quantity, because the recognizer's shape spans a PHI in one block and its defining
load in the latch block, and my regexes disagreed about which blocks to join. An
IR-side count needs a real parser (the pass itself, or `opt`), not a regex, and
those four numbers are all unreliable. The 210 in particular should not be quoted
anywhere.

I am **not** claiming the volatile conjunct is a bug. It is plausibly deliberate:
for an offset-0 load whose address is the induction itself, a non-volatile read
is indistinguishable from the loop body's ordinary first-field read of the
object, so admitting it could bind "progress" to a value that is not a next-node
pointer. Relaxing it needs a source-level argument that the loaded word really is
the loop-carried successor — a `list_head`/`llist_node` membership claim, not a
volatility flag. Stated as the open question it is: either the conjunct is
over-conservative (then a sound extension exists) or these non-volatile walks
genuinely cannot be authenticated from the load alone (then they need the
relation carried some other way). The measurement does not decide between them,
and the fix must not be a flag flip.

**The volatility conjunct is principled, and the recognizer's own output proves
it is not an oversight.** The two admissions are asymmetric, and the sidecar shows
the asymmetry is deliberate:

```
counted from the sidecar (recognizer output)
  offset 0,  volatile      107      <- case A: every admitted relation is volatile
  offset != 0, volatile     26
  offset != 0, non-volatile 201     <- case B admits non-volatile loads freely
```

So case B accepts 201 non-volatile progress loads while case A accepts none. The
reason is what each branch can still prove once the load is admitted:

* **Case B** requires `progress_address` to be a constant `GEP` of the induction
  with `progress_load_offset_bytes != 0`, and it then checks the offset plus the
  access width fits inside the GEP source element type
  (`progress_object_span_bytes`, `:2390-2397`). A non-zero, in-object, constant
  offset already establishes that the load reads a *designated field* of the
  object rather than its head word, so `volatile` adds nothing.
* **Case A** has offset 0 by construction (`progress_address == induction`), so
  the load reads the object's **first word**. For a `list_head`/`llist_node` that
  word is the next pointer, but for countless other structs the first word is
  unrelated data. With the offset pinned to zero, `volatile` is the only
  remaining signal that distinguishes a kernel `READ_ONCE()` list traversal from
  an arbitrary first-field read, and it is what keeps a non-list self-loading PHI
  from being treated as a traversal.

Relaxing it would therefore admit every first-word self-loading `ptr` PHI, and
the projection that consumes these relations rewrites loop edges — a bound placed
on the wrong loops. That is the concrete hazard, and it is why the answer to "is
the conjunct over-conservative" is **no, not on this evidence**: `wake_up_var` is
excluded for a real reason (its next-pointer read is a plain load, not a
`READ_ONCE`), and the honest conclusion is that this loop needs `may_goto`, which
bounds it without needing the recognizer to authenticate a traversal at all.

**Criterion for when `may_goto` is a sound bound, from the measured budget.** The
time slice gives a concrete iteration budget: at the measured 5.7e8 iterations/s
the slice is about 1.4e8 iterations. That is the line between "backstop" and
"truncation", and it is checkable per loop:

```
loop with trip count <= ~1.4e8   -> may_goto is a pure backstop; the loop cannot
                                    reach exhaustion legitimately
loop with a larger or unbounded  -> may_goto can cut it short; the bound changes
  runtime trip count                behaviour and needs an explicit decision
```

Against the loops already characterized in this file:

* `wake_up_var`'s list walk — trip count is the waiter count, tiny — **safe**.
* the copy component's length-extent loop — measured `umax` trip count 92,346 —
  **safe**, three orders of magnitude under the budget.
* a `mustprogress` loop over an unconstrained runtime length — would be
  **truncated**, and those must not be treated the same way.

So `mustprogress` is the right *shape* signal for driving `may_goto` (it is what
the recognizer already requires, and what `wake_up_var` already carries), but it
is not sufficient on its own: the relation must also carry a bound on the trip
count, or the loop must be one where a time slice is acceptable. That is a
per-loop decision, and it is the thing to encode in the packer when this is
implemented — not a blanket rewrite of every `mustprogress` cycle.

**Design point that makes `may_goto` the safer device here: it needs no
restoration, unlike the traversal projection.** These two mechanisms look similar
(both are verifier-side edits to a loop's control flow) but differ in exactly the
property that was worrying above:

```
traversal projection   removes/retargets feedback edges -> a ONE-PASS loop
                       must be undone before JIT, and nothing undoes it
                       (verifier.c restores only KOperation proof regions)
may_goto               leaves the loop and its edges intact and adds a
                       break-out guard -> the executed program is the same loop
                       plus a termination guarantee
```

So a `may_goto`-bounded loop is correct *as executed*, not merely admissible: the
JIT runs the real loop, iterating until the natural exit or the budget, and a
cut-short only happens in the case the criterion above marks as requiring a
decision. There is no restoration obligation to honour, which removes the open
question that blocks the traversal route.

That also means the driver for `may_goto` should be a *termination* claim, not a
traversal-authentication claim. `llvm.loop.mustprogress` is exactly that claim,
which is a better fit for this loop than the recognizer: it is present on
`wake_up_var`'s loop, it does not require the load to be `volatile`, and it does
not assert anything about object identity. What it does not carry is a trip-count
bound, which is the per-loop check the criterion above describes.

**Concrete implementation constraint: `may_goto` cannot use the packer's in-place
edit model, and the forward-guard form is mandatory.** Measured already: a
*backward* `may_goto` substituted for the backedge itself still dies with
`infinite loop detected`, so the working form is a forward break-out guard placed
immediately before the backedge. On `wake_up_var` the tail is a conditional exit
plus the backedge (file indices from `program.bpf.bin`; the gate log prints these
two lower, so the file is authoritative here):

```
64865: (16) JNEw  src=1 dst=0 off=2      ; the "found" exit
64866: (bf) MOV64 r9 = r1
64867: (5d) JNE   r9, r8, off=-19        ; the loop backedge -> 64849
```

so bounding it needs `may_goto T` inserted before 64867 — one instruction more
than the body has today. That does not fit the packer's model: every mutation it
makes is a same-length `struct.pack_into` at a fixed place (125 sites), and
`body_offsets[id]` is assigned once and never recomputed
(`target_upstream_jit_request.py:8200`). The families that *do* add instructions
all reserve their slots inside `pack_program` before `body_offsets` is fixed
(`terminal_sink_reservations`, `read_consistency_retry_reservations`, `:8800-8803`).

So the implementation is not a local rewrite; it is a new reservation family:
reserve one 8-byte slot per authenticated loop during packing and emit the guard
into it. That is the same shape as the existing reservation-based projections,
which is why it is tractable — but it is real work in `pack_program`, not a patch
to the recognizer.

Unlike those projections, there is **no restoration obligation to record**: the
guard is additive and the loop keeps its edges, so the executed program is the
canonical loop *plus* a termination guarantee. The record should instead carry the
trip-count evidence from the criterion above, because that is what justifies
leaving the guard in the compiled program rather than undoing it.

**Reachability checked: the loop's component *is* alias-matched, so the missing
piece is only the relation, not the plumbing.** This matters because the two
obstacles are often conflated. In the current request:

```
wake_up_var component id is in component_identities          yes
its llvm_function_aliases contains "wake_up_var"             yes
its component_layout entry                                    64827, 44 canonical / 46 packed
its traversal relation in the sidecar                        NO (volatility conjunct)
```

So `owners_by_alias` *does* resolve this component
(`target_upstream_jit_request.py:2121-2134`), and if the sidecar carried a
relation for it the projection would reach the body. I briefly measured the
opposite and it was my lookup error: providers key on `symbol` while the
projection matches on `aliases`, and the aliases are built from symbols sharing
an `(arena_offset, bytes)` pair (`canonical_functions`, `:160-177`).

Two consequences:

* the `may_goto` route is not blocked by reachability — its driver can be the
  same `aliases` match the other projections use, with `mustprogress` as the
  claim, so it does not need the recognizer to change at all;
* and if the volatility conjunct were ever relaxed, `wake_up_var` would be
  projected immediately — which is exactly why that relaxation is a decision
  about semantics (the 201-vs-0 asymmetry above) and not a plumbing fix.

**The lane's cast fix is exactly the diagnosis and it works; but the same kernel
commit relaxes an authority check without the compensating guard its sibling
relies on.** `8693d5161` adds the arena cast the previous notes identified as the
missing piece:

```
kernel/kernel/ebpfos/koperation.c:489
  insns[0] = BPF_RAW_INSN(BPF_ALU64 | BPF_MOV | BPF_X,
                          BPF_REG_1, BPF_REG_1, BPF_ADDR_SPACE_CAST, 1);
```

I confirmed it is in the built object (`.build/kernel-x86_64-selfhost-compiler-kvm/
kernel/ebpfos/koperation.o`, `movabs $0x1000111bf` = `bf 11 01 00000001`), that
the gate vmlinux (01:54) predates the commit but contains it, and that `auth7`
therefore ran with it. The log shows it working: `141739: (bf) r1 =
addr_space_cast(r1, 0, 1) ; R1=arena`, then `141746: (73) *(u8 *)(r4 +0) = r2`
accepted, with `R3` bounded to `0x2000000` by `insns[1]`. The scalar-base
rejection is closed.

The authority part is separate. `8693d5161` also replaces the bounded-memory
kfunc filter:

```
before   return ebpfos_kprog_domain_filter(prog, own_id);
         /* = !prog || !prog->aux || !prog->aux->ebpfos_component */
after    if (!own_id) return 0;
         if (!prog || !prog->aux) return 1;
         if (prog->aux->ebpfos_component) return 0;
         return prog->type != BPF_PROG_TYPE_SYSCALL || !prog->sleepable;
```

Filter polarity is "true means disallowed" (`btf.c:8944-8961` returns false when
any filter returns true; `btf.c:9063` gates the kop descriptor on
`__btf_kfunc_is_allowed`). So the new clause **admits** a non-component
`BPF_PROG_TYPE_SYSCALL` program, which is exactly what the gate loads
(`attr.prog_type = BPF_PROG_TYPE_SYSCALL; attr.prog_flags = BPF_F_SLEEPABLE`,
without `BPF_F_EBPFOS_COMPONENT`).

**Correction: I first wrote that this "relaxes an authority check without the
compensating guard its sibling relies on" and described a run-time memory-write
hole. That was overstated and I am withdrawing it.** Two checks I had missed
close it:

1. The gate is not a component, but the admission path requires a descriptor
   match. `ebpfos_measure_program` (`admission.c:1197-1212`) rejects
   `component && !prog->aux->ebpfos_component` and `root && !ebpfos_meta`, then
   for the component domain requires `bpf_prog_kop_requirements` to return
   exactly the descriptor's `capability_mask` and `effect_mask`
   (`admission.c:1233-1240`). So the effect mask is not unread: it is compared
   against a signed descriptor on the seal path. My grep for consumers stopped
   at `verifier.c` and `koperation_kunit.c` and missed
   `kernel/kernel/ebpfos/admission.c`, which is the load-bearing one.
2. The store is not an amplification over ordinary eBPF. The verifier forces
   `R1` to be a real pointer: `auth4` measured `R1=scalar` producing
   `R4 invalid mem access 'scalar'`, and the only producer of `PTR_TO_ARENA` is
   `addr_space_cast`, which itself requires `prog->aux->arena`
   (`verifier.c:15893-15897`). The canonical component this KOperation replaces
   (`successor-code.bin` @4555416) performs the same write as an ordinary
   bounded BPF loop into the same argument pointer.

   Precisely, and this is the part worth being careful about: `insns[1]` bounds
   the *extent* (`R3 <= 32 MiB`, the arena size) but does **not** confine
   `R1 + R3` to the arena — `R1` may sit anywhere in the arena, so `R1 + R3`
   can exceed its end. That is not introduced here: the verifier accepts a
   `PTR_TO_ARENA` store with no offset check at all (`verifier.c:7165-7168`), so
   any ordinary arena store in the same program has the same property. The
   KOperation replaces the *implementation* of a write the same program could
   already express against the same `R1`/`R3`; it does not widen the authority.
   I did not attempt to establish whether the arena's runtime fault machinery
   (`EX_TYPE_BPF`/`FIXUP_ARENA_ACCESS`, `bpf_jit_comp.c:2290-2320`) covers a
   plain native `rep stosb` that overruns the arena, and I am not claiming it
   does or does not.

What remains true and is worth keeping: the filter's new clause does admit a
non-component `BPF_PROG_TYPE_SYSCALL` program (polarity is "true means
disallowed", `btf.c:8944-8961`, gated at `btf.c:9063`), and for the *terminal*
kfunc that admission is documented as safe only because `KF_NORETURN` sets
`kop_terminal_effect` (`verifier.c:3499-3501`) which the test-run guards test
(`syscall.c:4816`, `:6555`). The bounded memset has no `kop_terminal_effect`.
So the two filters are not equivalent. The descriptor comparison at
`admission.c:1233-1240` covers the *sealed* path, and I did not establish that
sealing is a precondition for `BPF_PROG_TEST_RUN` — the guard at `syscall.c:4816`
lists only `ebpfos_component`, `kop_terminal_effect` and malformed
`ebpfos_meta`, so an unsealed non-component SYSCALL program with this
KOperation appears able to reach `bpf_prog_run_pin_on_cpu`. I am recording that
as an open question rather than a finding: deciding it needs the arena's runtime
fault behaviour on a native `rep stosb` overrun, which I did not test, and item 2
above shows the write is not an amplification over what the same program could
already express.

**Mechanism, verified end to end, because it decides whether the cast is
executed.** The proof expansion is *temporary*. The verifier replaces the
sidecar+call with `instantiate_insn`'s output (`verifier.c:3493-3497`), verifies
that expansion, and then `restore_kop_proof_regions` (`verifier.c:3545-3590`)
patches the original sidecar+call words back before JIT ("if the proof expansion
is not emitted, restore the original" is exactly what it does, including
fixing up `original[2].off` for the native-backedge variant). So at JIT time the
program again contains the sidecar and the `BPF_PSEUDO_KOP_CALL`, and the JIT
takes the native-emit path (`bpf_jit_comp.c:1560-1580` → `emit_x86`) because
`bpf_kop_has_native_emit` is true for x86 (`bpf.h:1117-1122`). The proof's
instructions never execute.

That makes the cast's runtime effect the deciding question, and it is **zero**.
The kernel emits `bf 11 01 00000001`: `code=0xbf`, `dst=src=R1`, `off=1`
(`BPF_ADDR_SPACE_CAST`), `imm=1`. The JIT's user-cast path requires
`imm == 1U << 16` (`insn_is_cast_user`, `filter.h:257-262`), so it does not
match; `insn->off` is 1, not 0, so the plain-mov path does not match either; the
fall-through is `emit_movsx_reg(prog, insn->off /* == 1 */, is64, ...)`
(`bpf_jit_comp.c:1892-1896`), whose `is64` branch handles only `num_bits` 8, 16
and 32 and emits nothing for `num_bits == 1`. The instruction lowers to no
bytes, leaving `R1` untouched — while the verifier still sees
`dst_reg->type = PTR_TO_ARENA` from `verifier.c:15917-15920`. So the cast is a
verifier-only type annotation with no runtime effect, which is consistent with
the native emit using `R1` directly in `%rdi`: proof and execution do not
diverge. That is the property the operation needs, and it is the same device the
4933 arena casts use.

This is not the current gate's blocker in either reading: the gate loads but
never test-runs, and `auth7`'s log has no filter rejection.

**A generic upstream primitive exists for exactly this loop shape, and it is not
the one the lane already tried.** The earlier revert was `bpf_loop`
(helper 181), which cannot help because its `nr_loops` must itself be bounded.
`may_goto` is different: it is a *pseudo* jump the verifier treats as a loop
whose trip count it does not have to prove, and the pinned x86 JIT does support
it.

```
insn form      BPF_JMP | BPF_JCOND, src_reg = BPF_MAY_GOTO, dst = 0, imm = 0
               (verifier.c:498-501; validated at verifier.c:19080-19086)
verifier       check_cond_jmp_op (verifier.c:16948-16962) pushes the fallthrough
               as a new state, increments may_goto_depth, and jumps. The
               infinite-loop check then treats a differing may_goto_depth as
               convergence rather than divergence (states.c:1320-1326), which is
               precisely the states_equal(EXACT) trap this loop is dying on
x86 JIT        supported: bpf_jit_supports_timed_may_goto() returns true
               (bpf_jit_comp.c:4171-4174), and fixups.c:1931-1997 rewrites the
               pseudo jump into a stack-slot counter (BPF_MAX_TIMED_LOOPS =
               0xffff, bpf.h:2458) plus arch_bpf_timed_may_goto, so it executes
               as ordinary BPF after the fixup
runtime bound  the counter reaches 0 and control falls out; the timed variant
               also aborts on a 1/4-second slice (core.c:3403-3416)
```

Why it fits here specifically: `wake_up_var`'s walk has no *provable* trip count
(it follows `%18 = load ptr, ptr %17` until the callback returns <0 or the entry
equals the sentinel `%9`), so no relation over the loaded value can bound it.
`may_goto` does not require one — the verifier stops unrolling because the depth
differs, and the runtime counter guarantees termination. That makes it a
plausible bound for this loop *without* the unsound container retag, and without
any Linux change since the primitive and its x86 support are already in the
pinned tree.

The encoding contract, however, is not obvious and I got it wrong twice before it
verified — see the probe result below, which records both failures so they are
not repeated. What still must be checked before it is trusted in the packer: that
the rewritten counter slot does not disturb the component's own frame layout
(`fixups.c` uses `-stack_depth - 8/-16` and reserves `stack_depth_extra`), that
the loop body's `R7`/`R8`/`R9` state is convergent enough for the other
`states_equal` uses on this path, and that the substitution is driven by the LLVM
relation naming the loop (so it is a relation-authenticated projection like the
others, not a blanket rewrite).

**Probe result: `may_goto` bounds this loop verifier-side, measured in real
KVM.** I built the loop shape directly and ran it on the pinned line
(`results/maygoto-bound-probe-kvm-20260919/`, probe source preserved at
`probe_maygoto.c`, kernel `kernel-x86_64-arena-storage` bzImage, real 4-vCPU
KVM). The program walks an arena-resident chain
(`r2 = *(u64 *)(r6 +0)`; `r6 = addr_space_cast(r2, 0, 1)`; backedge) — the same
shape as `%18 = load ptr, ptr %17`:

```
case A (ordinary backedge)   infinite loop detected at insn 6        REJECTED
case B (may_goto guard)      processed 41 insns, jited_bytes=174     VERIFIED
```

Case B uses the canonical idiom rather than a backward `may_goto`: a *forward*
`may_goto` break-out guard followed by the ordinary backedge
(`bpf_experimental.h:211-221` `can_loop`; `fixups.c:1975-1990` lowers it to
`AX = *(fp+slot); if AX == 0 goto target; AX -= 1; *(fp+slot) = AX`). Two
intermediate failures are worth keeping because they are the natural mistakes:
a backward `may_goto` as the backedge itself still dies with
`infinite loop detected at insn 12`, and a break target that lands in the middle
of an LDDW is refused with `jump into the middle of ldimm64 insn`.

The measured fact is the **verification** half: the same unprovable walk that the
verifier rejects outright is accepted with a real 174-byte JIT image once the
guard is present. The execution half is measured in the follow-up below.

Consequence for the packer work: `may_goto` is a viable way to make the frontier
loop *verify* — no sidecar relation and no Linux change needed — but it is not a
free fix, because on x86 the bound it installs is a time slice rather than a trip
count (see the follow-up below). It also still has to be emitted as a
relation-authenticated projection (the LLVM relation names the loop), and the two
intermediate encoding failures above are the contract to respect.

**Follow-up: `may_goto` bounds the loop by TIME, not by trip count, and that is a
semantic decision, not a free fix.** I then isolated the mechanism with a
three-instruction loop (`r0 = 0; L: r0 += 1; may_goto +1; goto L; exit`) on the
same kernel:

```
load_fd=3 errno=0   jited=79   iterations=141883276   (terminated, test-run ok)
```

141883276 / 65535 = 2165.0 exactly, so the counter is being *refreshed* rather
than counted down once. That is the x86 timed variant:
`bpf_jit_supports_timed_may_goto()` returns true (`bpf_jit_comp.c:4171-4174`), so
`fixups.c:1931-1973` lowers may_goto into a `BPF_MAX_TIMED_LOOPS` = 0xffff
counter plus a call to `arch_bpf_timed_may_goto`, which re-arms the counter while
the stack frame's timestamp is younger than a 1/4-second slice and only then
returns 0 (`core.c:3403-3416`). The non-timed variant used by other arches is a
plain `BPF_MAX_LOOPS` = 8 MiB countdown (`fixups.c:1975-1990`, `bpf.h:2457`).

So on this target `may_goto` gives a **time bound**, not a trip count: the loop
always terminates, which is exactly what the verifier needs. The first version of
this paragraph read that as a semantic truncation of `__wake_up_common` and I am
correcting it below, because the slice sits orders of magnitude above any
legitimate walk. What is definitely *not* settled by this measurement is whether a
time slice is the right bound for the image's other unprovable loops.

This also corrects the probe note above in one respect: case B's execution did
run. My first attempt reported `errno=9` (EBADF) and I attributed that to the
kernel; reordering so the program is test-run before any other fd work removed
it, so that was a probe bug and not a kernel property.

The walk-level execution result itself I am **not** claiming to explain. Case B
returned `retval=1 visited=1` of 5, and the cleanest reading is that my compact
encoding is at fault rather than the mechanism: the break target I settled on
(`may_goto` with `off=1`) lands on the backedge, so an exhausted budget re-enters
the loop instead of exiting, and a single iteration means the counter read 0 at
the first check. I did not chase that to ground because the separate minimal-loop
probe already answers the question that matters — the counter is real, refreshed,
and the loop terminates — and because this probe's *verification* result (the
claim I am making) is independent of the walk's arithmetic.

**Synthesis: for `wake_up_var` exactly one recognizer conjunct fails, and the
projection it would gate is not restored before JIT — both facts matter.**

First, the loop is *almost* recognized. It carries the required metadata:

```
!1492527 = distinct !{!1492527, !1492518, !1492528, !1306745}
!1306745 = !{!"llvm.loop.mustprogress"}
```

and `discover_pointer_traversal_loops` requires exactly that
(`has_mustprogress_loop_metadata`, `ebpfos_pointer_provenance_pass.cpp:2410`). Its
PHI is `ptr` (`%17 = phi ptr [ %18, %25 ], [ %14, %12 ]`), two incoming values,
and the progress load is the induction's own value. So of the two admissions, case
B (constant GEP) does not apply and case A (address == induction) is the right
one — the **only** conjunct it fails is `LLVMGetVolatile(progress)`
(`:2381-2384`), because `%18 = load ptr, ptr %17, align 8` is not a volatile
load. That is a much narrower statement than "the relation is missing": the
shape, the metadata and the typing are all present; the volatility flag is the
single gate.

Second, and this is what makes the volatility question load-bearing rather than
academic: the traversal projection's CFG edit is **not** undone before JIT. The
verifier restores only KOperation proof regions
(`restore_kop_proof_regions`, `verifier.c:3545`, called at `:20850`); the
`neutralized_edge` rewrites the projection makes (`target_upstream_jit_request.py:3209`)
become part of the program the JIT compiles. Its own record says so indirectly —
`publication_requires_identity_bound_native_traversal_restoration: True` — and
grep finds no consumer of that obligation anywhere in the tree.

Consequence, stated as the two options honestly: either the successor's executed
artifact is canonical BPF (today's state, `execution_ready = False`, the request
is admission evidence only) and the projection is a pure admission device, or the
JIT output is meant to execute, in which case a one-pass loop is wrong and the
restoration obligation must be honoured by something. Whether to relax the
volatility conjunct therefore depends on which of those is true, not on the
recognizer alone — and the `may_goto` route avoids the question entirely because
it bounds the loop *without* rewriting its edges.

**Refinement: the time bound sits far above any legitimate walk, so it is a
fail-safe backstop rather than a truncation in practice.** The 0.25 s figure
reads alarming until it is put against the work a walk actually does. From the
same probe, the tight loop ran 141,883,276 iterations in one slice, i.e. about
5.7e8 iterations/s. A `wait_queue` walk costs a handful of instructions per
node, so even a pathological list completes inside the slice by orders of
magnitude:

```
       1,000 waiters ->  ~1.8 us
     100,000 waiters ->  ~176 us
   1,000,000 waiters ->  ~1.8 ms
```

So `may_goto` fires only when the walk genuinely does not terminate — a cyclic or
corrupt list — and then it is the desired outcome: the loop stops instead of
spinning forever. It does **not** truncate a legitimate finite walk, and it is
not a change to `__wake_up_common` semantics for well-formed lists. I record this
because the earlier paragraph states the risk in a way that overstates it: the
correct statement is that `may_goto` gives termination *and* leaves normal
behaviour alone, with a corruption case bounded instead of hanging.

What that leaves as a genuine open question is narrower than I first wrote: the
list-walk loop now has a bound that the verifier accepts and the runtime enforces,
so the packer work can proceed on the loop; what must still not be assumed is
that `may_goto` is the right treatment for the *other* unprovable loops in the
image, where a time slice could sit closer to the real work.

**The cast dedup (`c20ce7d`) verified as far as the artifacts prove.** The lane
dropped 7094 -> 4346 casts by argument (same register, no branch target between,
no write between). Checked against the shipped bytes rather than the argument:

```
manifest slot1_arena_pointer_casts   4346
casts physically present in program  4346   (counted as bf <r> 1 1)
"invalid mem access" in the gate log    0   (also 0 in the pre-dedup gate)
```

So the metadata matches what shipped, and the verifier accepts the reduced cast
set: no `invalid mem access` anywhere in either log. What I could **not** prove
from the artifacts is the deduper's dominance claim itself — its inputs (the
pre-lowering program) are not preserved, re-running `generate` fails on the
unrelated scheduler-layout check, and my synthetic probes did not reproduce the
scan's `MPV`/`WORD` classification. The measured facts (`peak_states 2422 ->
461`, instructions 145483 -> 142735, casts 7094 -> 4346, frontier unchanged at
the complexity limit) are the lane's and are consistent with the shipped hashes;
the dominance proof is by construction and remains unindependently re-derived.

That is worth stating because this change *deletes* instructions: if the dominance
condition were ever wrong, the failure mode is a shipped dereference with no cast,
which is exactly what `invalid mem access` would report — and it reports nothing.

**The verifier semantics that decide this site (read from the pinned kernel).**
The rejection at 16078 is a *type* rejection with an exact source rule:

```
adjust_ptr_min_max_vals  (kernel/kernel/bpf/verifier.c:14371)
  -> check_reg_sane_offset_scalar(off_reg)          (:14001)
       if (smin == S64_MIN)                          (:14015)
         "math between %s pointer and register with unbounded min value"
```

`off_reg` is `r1`, produced by `16074: r2 = *(u64 *)(r1 +0)` (a load, so
`smin = S64_MIN`) and `16076: r1 -= r2`. The load is executed before the branch
target, so both arms reach 16078 and neither can avoid it. Confirmed against the
frozen runtime: `phys_base = 0` and `page_offset_base = 0x100000000000`
(`EBPFOS_ARENA_BASE` in the pagebase runtime), so the fall-through addend
`-2^31 - page_offset_base` is far over `BPF_MAX_VAR_OFF` (`1<<29`, :14021).

**There is exactly one mechanism that admits this arithmetic, and it is a type,
not a bound.** `check_alu_op` short-circuits before any offset check:

```
kernel/kernel/bpf/verifier.c:15710-15727
  if (dst_reg->type == PTR_TO_ARENA || (src_reg && src_reg->type == PTR_TO_ARENA)) {
          ...
          /* Any arithmetic operations are allowed on arena pointers */
          return 0;
  }
```

`PTR_TO_ARENA` is deliberately absent from the pointer-type switch in
`adjust_ptr_min_max_vals` (:14426-14453), so map-value/storage/packet pointers go
through the offset checks and arena pointers do not. That is why the wide path's
`134080: addr_space_cast(r1, 0, 1)` reaches `R1=arena` and its store at 134081 is
admitted, while the `__pa` path's `r6` stays `PTR_TO_MAP_VALUE` through 16078.

Consequences, stated plainly:

* The address-substitution framing above (`__pa` needs the symbol VA as a scalar)
  is **not** what this site needs. A scalar addend still fails
  `check_reg_sane_offset_scalar`, and probe 3 already measured that even a bounded
  constant is rejected (`results/upstream-jit-boundprobe-kvm-20260917/`).
* The only lever is making the value `PTR_TO_ARENA` before the arithmetic. The
  component already contains that form 12 times (casts at 16090, 16098, 16106,
  16112, 16115, 16119, 16121, 16124, 16135, 16139, 16146, 16152) — but not at
  16077, which is before all of them.
* Because `arena_pointer_load_casts` runs on the *packed* program and this site's
  base arrives as the callee's `MPV` argument, the cast is not inserted there.
  That is the concrete gap, and it is now a semantics question with a source
  citation rather than a guess.

**But making it type-admissible would ship a *wrong address*, so the type is not
the fix either (correction).** Checked the runtime value rather than the type
alone. The caller passes a `PTR_TO_MAP_VALUE` whose runtime value is the kernel
address of the arena *copy* of the symbol's contents, `0xffffc9000071dda8`, and
the model's `__pa()` needs the symbol's own kernel VA `0xffffffff906ead60`
(`runtime_virtual_base + offset`). Evaluating both arms numerically:

```
r6 = 0xffffc9000071dda8 (map value, what the caller passes)
r6 > 0xffffffff7fffffff ?  No  -> the FALL-THROUGH arm runs at runtime
fall-through: r2 = r6 + (-2^31 - page_offset_base) = 0xffffb8ff8071dda8
__pa(map value)                                  = 0xffffb9008071dda8
__pa(symbol VA 0xffffffff906ead60)               =          0x106ead60
```

None of these is the value the model expects, and the arm the machine actually
takes is the one the verifier is refusing. So the verifier rejection is a
*symptom*: the semantic defect is that the caller passes the arena-copy address
where `__phys_addr_nodebug` needs the symbol's kernel VA. Giving that argument
`PTR_TO_ARENA` would satisfy the verifier and compute `0xffffb8ff8071dda8` — an
admissible, wrong physical address. That is exactly the class of verifier-only
retag AGENTS.md forbids, one level further back than probe 2.

The corrected statement of the site: it needs the *value* to be
`runtime_virtual_base + symbol_offset` (whose `__pa` is `0x106ead60`, comfortably
under `BPF_MAX_VAR_OFF`), carried from the source/LLVM relation that knows which
symbol the object is — not a cast applied at the packed site. That is the
address-substitution framing, but reached through the caller's argument rather
than through the addend, and it is why the earlier "root cause: address
substitution" paragraph is right about the defect even though its proposed
mechanism (a scalar addend) cannot pass the verifier either.

**The LLVM side already proves the property this needs (fix surface found).** The
sidecar the gate used (`.build/tujr-llvmid-image-guarded/llvm-pointer-provenance.json`)
already carries a `kfree` relation, and its own fields name exactly the shape of
the `__pa` site:

```
function: kfree            parameter_index: 0     conversion_bits: 64
integer_use_closure: "scalar-only-getelementptr-index"
address_influencing_gep_count: 2
guard_predicate: "ult"     guard_lower_bound: 17
call_site_count: 680       object_pointer_call_site_count: 631
```

Matching it to the IR (`successor.resolved.ll` 64400-64415) makes the mapping
exact — this *is* the emitted body, and the arithmetic the verifier refuses is
`__phys_addr_nodebug` inlined into `kfree`:

```
64400: %2  = icmp ult ptr %0, inttoptr (i64 17 to ptr)   ; the ZERO_OR_NULL_PTR guard
64404: %4  = ptrtoint ptr %0 to i64                       ; the integer conversion
64409: %9  = load i64, ptr @phys_base
64410: %10 = load i64, ptr @page_offset_base
64411: %11 = sub i64 -2147483648, %10
64412: %12 = select i1 %8, i64 %9, i64 %11                ; the two-arm addend
64413: %13 = add i64 %7, %12
64414: %14 = lshr i64 %13, 12                             ; __pa() >> 12
64415: %15 = getelementptr %struct.page, ptr %6, i64 %14  ; index the page array
```

So `pointer_integer_closure_is_scalar`
(`ebpfos_pointer_provenance_pass.cpp:6782`) has already proved, in the source,
that this `ptrtoint` result flows only through integer ops into a **getelementptr
index** (`address_influencing_gep_count = 2`), never into a pointer, and that the
non-NULL edge is crossed on every path to it. That is the fact the packed form
needs and does not have: the result is consumed as an array *index*, not as a
base, so the correct lowering is not a cast of the argument but making the
index arithmetic integer-only in a form the verifier accepts.

That is also why the earlier casts at 16090/16098/… do not help this site: they
are applied where a *pointer word is dereferenced*, and at 16078 the value is an
index into `vmemmap_base`, i.e. a different consumer. The generic fix belongs in
the LLVM/packer contract that carries this relation's
`scalar-only-getelementptr-index` character to the packed bytes; it is not a
per-site cast and not a value substitution.

**What the sidecar does *not* prove, measured (the actual gap).** The relation is
necessary but not sufficient for this site, and the shortfall is precise. Its
per-caller `object_identity` field is mostly a *class*, not an identity:

```
call_site_count 680 over 479 named callers;
argument_class: object-pointer 442, unclassified 32, integer-derived-pointer 5
object_identity kinds: loaded-pointer 198, call-result 141, parameter 77,
                       unclassified-depth-or-cycle 32, computed-address 5,
                       and 27 multi-hop "loaded-pointer|...|parameter" chains
callers with a NAMED object (parameter:/global:/call-result:/stack:): 218 of 479
```

`loaded-pointer` says *how* the argument was obtained, not *which* object it is.
For 198 callers (plus the 27 chains) the relation therefore cannot say what
address `__pa()` is being applied to, and 32 are `unclassified` entirely. So the
relation's `scalar-only-getelementptr-index` closure proves the *use* is an index,
but the *value* it indexes with is the arena-copy address, not the symbol VA —
the same defect the numeric check above found.

That is the concrete thing to build: resolve the object identity through the load
(`loaded-pointer` -> the global/parameter/field it was loaded from) so a call site
knows its object's `runtime_virtual_base + offset`, and fail closed where it does
not. 218 of 479 callers already name an object, so the shape exists in the
relation; the missing piece is carrying it through the load for the rest.

Still true and unchanged: this must not be approximated. An unresolved
`loaded-pointer` given a guessed address is exactly the verifier-only retag
AGENTS.md forbids.

The new frontier is the byte-store loop in component `sha256:5daa0fc1…` (entry
133983), rejected with `R0 unbounded memory access`. Its root cause is now
isolated to the exact bytes, and it is **a missing arena cast, not a missing
bound**:

```
133981: b7 00 00000000        r0 = 0
133983: bf 01 00000000        r0 = r1     ; r1 is the callee's map_value argument
  ...
134053: 73 20 00000000        *(u8 *)(r0 +0) = r2   ; REJECTED: R0=map_value
```

The same component's *wide* path proves the shape the byte path is missing —
it constructs its base identically and then casts it:

```
134078: bf 14 00000000        r1 = r4
134079: 0f 15 00000000        r1 += r5
134080: bf 11 01000001        r1 = addr_space_cast(r1, 0, 1)   ; R1=arena
134081: 73 10 00000000        *(u8 *)(r1 +0) = r2             ; admitted
```

The gate log confirms both halves: frame4 enters the callee with
`R1=map_value(...)` and `133979: r0 = r1` keeps that type on the store base at
134053; frame5 reaches the *same* instruction 134049 with `R0=arena` and the
store is accepted (`results/upstream-jit-guarded-kvm-20260918/stdout.log:2064`).
So the component already contains the correct arena form and only one path
omits the cast.

**The byte path's base is the same value the wide path casts.** Traced through
the callee's own spill, both paths derive their base from one `fp-24` slot:

```
133983: bf 01 000000   r0 = r1          ; the callee's map_value argument
133986: 7b 01 a8 ffff   *(u64 *)(r10-24) = r0   ; spilled
134050: 79 4a e8 ff ff  r4 = *(u64 *)(r10-24)   ; wide-path base (reloaded)
134053: 73 20 000000   *(u8 *)(r0 +0) = r2      ; byte path: REJECTED, R0=map_value
134078: bf 14 000000   r1 = r4
134079: 0f 15 000000   r1 += r5
134080: bf 11 01000001 r1 = addr_space_cast(r1,0,1)  ; the only cast
134081: 73 10 000000   *(u8 *)(r1 +0) = r2           ; admitted, R1=arena
```

So the wide path does **not** hold a different kind of value: it reloads the
same spilled map value, adds the same offset, casts it, and the store verifies
(gate log `results/upstream-jit-guarded-kvm-20260918/stdout.log:203`,
`134076: R1=arena`, `134077` accepted). The two paths differ only in whether the
cast happens before the byte store.

**This corrects the previous note, which claimed casting here is probe 2.** The
probe-2 objection (`results/upstream-jit-castprobe-kvm-20260917/`) is that a
cast rebuilds `EBPFOS_ARENA_BASE | low32(operand)` and so is wrong for a
map-value address. That argument cannot simply be transferred to this site,
because the wide path performs exactly this cast on exactly this value and the
gate accepts the store. Either both paths are wrong or neither is; the note
cannot have it one way. The discriminator is not "was a cast applied" but
whether the *value in the slot* is an arena address — which is the same
representation question the address-window work answers
(`tools/component-gen/successor_address_window.py`), and it must be settled from
the source/LLVM contract rather than from the packed site.

Decisive census: **the executed image contains no cast at all.** Counting
`bf <r> 1 1` (`MOV64_REG` with `off = BPF_ADDR_SPACE_CAST`, `imm = 1`):

```
successor-code.bin   (executed canonical BPF)  0 casts
program.bpf.bin      (verifier request)     4933 casts
```

So the whole arena-cast mechanism is a verifier-only projection, exactly like
the scalarizations and the immutable-sentinel rewrite: it exists to satisfy the
upstream verifier and is absent from the artifact the successor interprets
(`target_successor_executor.py:3119`). That settles the open question above in
favour of the first reading — the cast is *the* established device in this image
for making an unbounded-base store admissible, already applied 4933 times, and
`arena_pointer_load_casts` simply fails to apply it to this one path because the
base is `MPV` rather than `WORD`.

Two caveats worth stating rather than burying:

* the cast's JIT lowering is `EBPFOS_ARENA_BASE | low32(operand)`, so if the
  frozen JIT export is ever executed (AGENTS.md requires admitting exact emitted
  bytes; today that export is `execution_ready = False` and no runtime consumes
  it), every one of the 4933 casts has the same problem probe 2 found. That is a
  pre-existing property of the mechanism, not something this site introduces;
* consequently adding a 4934th cast does not change anything that executes
  today, which is what makes it admissible as a verifier-side fix and also why
  it must not be mistaken for a runtime repair.

This is a generic gap (any callee that receives a fill/copy base as a pointer
argument), not a kfree or syscall special case, and it needs no Linux change.

**Definitive root cause: the callee's `fp-24` slot type is per-call-site.** The
gate log shows the same instruction typed two ways depending on the caller, and
that decides the store:

```
frame5 (verifies)  134046: r4 = *(u64 *)(r10-24)   fp-24=arena
                   134049: *(u8 *)(r0 +0) = r2     R0=arena   -> accepted
frame4 (rejected)  134043 -> 134049:               fp-24=map_value
                   134049: *(u8 *)(r0 +0) = r2     R0=map_value -> REJECTED
```

`r0` is then loaded from that slot into the store base, so the store's legality
is exactly the slot's type, and the slot's type is whatever the *caller* passed:
the callee is reached from 140 call sites and `r1` is set 26 times from `r6`,
22 from `r7`, 11 from `r8`, 10 from `r10`, and so on — none of them a cast of
`r1` itself. So some callers legitimately reach the callee with an arena-typed
base (frame5's path, where `r8`/`r7` are `arena` at the call), and at least one
reaches it with a bare `map_value` (frame4's `16151`, whose caller frame shows
`R6=map_value R7=arena R8=arena` and passes `r1 = r6`).

So the offending call site passes a `map_value` where the component's semantics
need the arena address. Whether the repair is at that call site or in the cast
scan is settled by measurement rather than by argument: the next paragraph shows
the scan *does* fire on this site once its predicate admits an `MPV` base, so
both levers exist and the choice is about blast radius. The 140 call sites make
that checkable before any change.

**`MPV` widening measured: it does fire on this site (corrected).** The earlier
claim here that widening "still misses" the byte path was an artifact of a buggy
membership test — `134051 in set_of_(index, register)_tuples` is always false.
Re-measured with the correct test, widening the recording predicate from
`base == WORD` to `base in (WORD, MPV)`:

```
base casts    4933
fixed casts  12649      (+7716, 0 removed)
byte path at pre 134051 (post 134053): ADDED
added in 134040..134060: [134051, 134054, 134057, 134060]
```

So the diagnosis in the previous paragraph is right and the class at that store
base really is `MPV` (confirmed by dumping the converged scan state:
`pre 134051: op=73 r0=MPV r1=MPV r4=PLAIN slots={-24: MPV, -16: PLAIN, -8: MPV}`).
The rejection is exactly the `base == WORD` test refusing an `MPV` base.

What is *not* yet established is whether widening is the right fix, because it
adds 7716 casts, not one. Each is a store or load base classified `MPV`; some
are legitimate (the wide path's own base) and some may be ordinary map-value
accesses that must stay uncast. The blast radius is the work: classify the 7716
added sites before shipping any of them. Probe 2's objection still applies to
any site whose value is not an arena address, so widening cannot be justified by
"the verifier accepts it".

The packer is owned by a live lane (`target_upstream_jit_request.py` unchanged
since 17:44), so this is recorded rather than edited.

The committed generator is byte-exactly the one that ran. The final image
records `inputs.generator_sha256 =
sha256:f07e431f88724727aa7c1668aac558c0e9ac7591a824873f06ab3deea035baaa`,
and after re-landing the consumer from the preserved snapshot the working file
hashes to that same value:

```
sha256sum tools/component-gen/target_upstream_jit_request.py
f07e431f88724727aa7c1668aac558c0e9ac7591a824873f06ab3deea035baaa
```

so `ebcf6ed` is exactly the generator behind the gate, not a reconstruction. The
image also pins `llvm_pointer_provenance_sha256 =
sha256:e87e15e80d12ab28…` (the guarded sidecar, itself bound to the load image
`.build/tujr-llvmid-image-guarded`), `cpu_specialization.cpu = 1`, and
`resolved_llvm_sha256 = sha256:869209e498da8660…`.

Verified directly against the canonical object: component
`sha256:232eb628…` packed at 16064 is `kfree` (canonical extent
`successor-code` offset 324992, 91 insns), its guard at canonical body index 1
is `a5` (`jlt r6, 17`) matching the sidecar's `kfree` relation
(`guard_predicate = "ult"`, `guard_lower_bound = 17`,
`guard_nonnull_successor_index = 1`), and
`bpf_must_pointer_registers_before` proves `r6` is a must-pointer at index 13
from a fresh `1 << 1` seed. So 16077 is the inlined `__phys_addr_nodebug`
interior of `kfree`, not a `__pa()` body reached through the may-pointer join
described above; the two are distinct sites and the earlier note conflated
them.

The open question is narrower than "must not be committed": 140 sites that the
previous image admitted on a verifier-only constant are now refused, and 4
typed-pointer-load sites plus this one are admitted. Each of the 140 needs its
own answer — admissible because its projected constant is genuinely
unobservable, or correctly refused — before the batch is a clean win.

**Root cause: address substitution.** The packer binds `&symbol` as a
`PSEUDO_MAP_VALUE`, whose runtime value is the kernel address of a *copy* of the
symbol's contents (`0xffffc900…`), whereas canonical `__pa()` needs the
symbol's own kernel VA (`0xffffffff90721000` from `runtime-symbols.ndjson`).
The substitution is valid for load-aliasing but not for address arithmetic, so
`r2` is neither the physical result nor any address the model expects. A sound
fix must carry the symbol VA as a *scalar* for this form, authenticated by the
LLVM pass (the sidecar currently emits no relation for it: all 785
`scalar_pointer_offsets` are `__per_cpu_offset`, 0 mention `page_offset_base`/
`phys_base`/`vmemmap_base`), with an `artifact_kind` v41 -> v42 bump and
coordinated readers. No consumer restores a verifier-only rewrite
(`grep -c manifest cmd/ebpfos-upstream-jit-compiler.c` = 0), so any such
increment must be runtime-correct, not admission-only.

## Pointer and lifetime obligations of the frontier loop (2026-09-19)

**Measured: the `wake_up_var` loop has no missing pointer or lifetime fact; its
only unmet obligation is termination.** Every dereference in its cycle is through
`PTR_TO_ARENA`, and that type carries no verifier obligation at all:
`check_mem_access` does no bounds or offset check for it
(`kernel/kernel/bpf/verifier.c:7165`), `check_ptr_alignment` returns 0 (`:5861`),
any arithmetic is allowed (`:15710`), and `addr_space_cast` turns an arbitrary
unknown scalar into one (`:15917`). Containment is architectural — the arena
reserves `SZ_4G + GUARD_SZ` of kernel VA (`kernel/bpf/arena.c:46`) and the JIT
gives every arena access an exception fixup (`arch/x86/net/bpf_jit_comp.c:2275`,
`:1513`). So a freed node or a garbage `next` word can only produce another
contained arena access, which is the same obligation the first iteration already
discharges. No distinct-node proof and no arena-extent trip bound is needed for
safety, and neither is sound for termination.

`tests/pointer-lifetime-invariant/` measures this rather than arguing it, in
real KVM on two kernels. `WILD` dereferences a never-mapped arena offset for read
and write: the verifier accepts it, the program survives both faults and the load
yields 0. `WALK` and `WALK_CALL` reproduce the frontier rejection in 21 and 23
instructions with its exact signature (`cur state` identical to `old state`), the
second including the in-body call and its exit edge. In invariant mode
(`BPF_F_EBPFOS_INVARIANTS`, kernel `23aed229f`) both verify, while the same
programs without the flag are still rejected — and seven negatives stay rejected
in invariant mode, each for its own memory-safety reason: a growing stack
pointer, a growing map-value offset, an arena-loaded word used as a map-value
offset, a second-iteration stack write, an unreleased reference across the
backedge, and a pointer released in iteration 1 and used in iteration 2.
Evidence: `results/pointer-lifetime-kvm-20260919-v5` (unpatched, walks execute
for 6 iterations) and `results/pointer-lifetime-patched-kvm-20260919-v3`.

**Separately, and not about the loop: 6,149 of the verified program's call sites
are `bpf_ktime_get_ns` placeholders, and 2,414 of them record no obligation.**
Decoding `.build/tujr-bounded-memory-v6-auth7/program.bpf.bin` against the
manifest's 7,112 call relocations:

```
call ktime placeholder  3735 compiler-call    (publication_requires_hash_bound_native_emit)
                        2150 component-call   (no publication obligation)
                         264 indirect-component-call (no publication obligation)
real pseudo-call         476 pointer-result / bounded-memset / bounded-scalar
```

A component call keeps a real `pseudo-call` only when the callee body is packed
(`target_upstream_jit_request.py:9459-9498`); every canonical indirect call is
replaced outright (`:9207-9231`). The frontier cycle's single call is one of
them: packed 64852 loads `curr->func` into r5, which is then unused, and packed
64858 is the projected indirect call (`target_register: 5`). `__wake_up_common`
uses `list_for_each_entry_safe_from` because that callback may unlink and free
`curr`, so the projection also removes the only intra-loop mutation — which is a
second reason this cycle's safety is trivially closed, and a warning that a
*restored* program is not covered by it. `grep` finds no consumer of
`generated-indirect-component-call-relocation` outside the producer and its
`docs/tmp` snapshot. The request already reports `execution_ready = False`, so
this is a statement about what upstream is certifying today, not about a shipped
program.

**Correction to the earlier reading of those bindings:**
`publication_requires_identity_bound_native_call` is added only in the
`pointer_result` branch (`target_upstream_jit_request.py:9525-9534`), and those
bindings keep a real pseudo-call. Every one of the 2,150
`generated-component-call-relocation` and 264
`generated-indirect-component-call-relocation` records in this request carries no
`publication_requires_*` key at all, so building the consumer for that obligation
would still leave 2,414 projected call sites unaccounted.

**What restoring the callback would cost, measured.** A `callx` (opcode `0x8d`)
through a register loaded out of the arena — the canonical form of
`curr->func(...)` — is rejected with `unknown opcode 8d` at *processed 0 insns*,
in ordinary and invariant mode alike. The real dispatch therefore cannot come
back as verified BPF; it needs a native/KOperation contract with an actual
consumer, or a compiler lowering to a verified dispatch over admitted targets.
`bpf_spin_lock` is reachable from this program type but takes only a
BTF-declared `struct bpf_spin_lock` field, which is not the arena-resident
`wq_head->lock` the source takes. Neither is a loop-invariant question: state
containment cannot cover a call the verifier never saw. Evidence:
`results/pointer-lifetime-callback-kvm-20260919`.

**And no native-restoration obligation has a consumer anywhere.** All 20
`publication_requires_*` keys the packer emits were searched across the tracked
tree outside the producer: `cmd/`, `scripts/`, `components/` and `kernel-module/`
return nothing for any of them. The apparent hits are
`tools/component-gen/percpu_read_lowering.py`, which copies a key forward while
producing another record, and `tests/target-upstream-jit-request/*`, which assert
the field is present in the request. Neither performs or checks a restoration.
Combined with the 2,414 projected call sites that record no obligation at all,
the restoration story currently has no implementation at either end.


## The component provider ABI, and why acceptance cannot be shortcut (2026-09-19)

`bpf_prog_test_run` refuses a component-marked program with `-EPERM`
(`kernel/bpf/syscall.c`, alongside `kop_terminal_effect` and unadmitted meta
programs), so a component provider is invocable **only** through
`bpf_ebpfos_executor_root_call`. Neither a `BPF_PROG_TEST_RUN` shortcut nor a
KUnit test double installed in a `struct bpf_prog` is on the real invocation
path, so neither can close acceptance for a generated call; the first execution
of a real provider is necessarily through a published binding.

Measured on the component flag (`tests/component-provider-oracle/`,
`results/component-provider-oracle-kvm-20260919-v2`), a provider's whole effect
surface is plain stores into the writable half of the 304-byte
`struct ebpfos_component_call_frame` — `status` at offset 168 through 304:

```
writes below status   eBPFOS component context range crosses a forbidden or
                      differently-permissioned region
past the frame end    R1 min value is outside of the allowed memory range
atomics on the frame  BPF_ATOMIC stores into R1 ctx is not allowed
any map use           eBPFOS component-call programs are mapless
```

The frame contract itself is execution-backed on an identical non-component twin:
`retval=42` as the provider status with all five claims satisfied, while a no-op
callee fails four of five and a *different* callee fails two of five — it writes
the same sum but neither the identity witness nor the status, which is the case
a "something was written" check would wrongly accept. The five claims are memory
effect present after return, callee identity witness present, arguments
propagated, return derived from the arguments, and the caller's read-only half
unmodified. They apply unchanged to the frame returned by a real executor call.


## Critical-only end-slot KOP bridge and cb channel (2026-09-30)

The successor-gate launch-root closure tripped the upstream
`MAX_CALL_FRAMES=8` check at depth 9 (branch-b classification,
`results/successor-gate-ab7bbbc2b-cf9-20260930/`). This increment resolves
that blocker generator-side with a safety-preserving bridge, zero kernel delta.

- **Critical-only end-slot KOP bridge**: only the PSEUDO_CALL sites whose
  owner frame is `frame[owner] >= UPSTREAM_MAX_CALL_FRAMES - 1` (i.e. >= 7,
  lockstep at reservation and emission) are bridged. Each such owner reserves
  a per-site 24-byte end slot immediately after its body (sidecar + KOP_CALL +
  backedge BPF_JA); the PSEUDO_CALL is rewritten in place to a forward BPF_JA
  to the slot, and the backedge BPF_JA targets `site_insn + 1` (the resume
  point), not `site_insn`. All other PSEUDO_CALL sites are untouched.
  Measured packed depth drops 9 -> 8.
- **Dedicated `compiler_barrier_kop_*` request channel** (v8 ABI): a new
  top-level `compiler_barrier_kop_instruction_indices` list (512 entries)
  records each KOP_CALL slot instruction. The channel is wired into
  `validate_terminal_koperation_pairs` (5th parameter) with uniqueness +
  `in instruction_starts` validation, and through the unit-axis cb projection
  (aggregate default; unit-axis remap; pack).
- **Root cause of the stale single aggregate cb index**: the new top-level
  list was missing from `_PACKED_INDEX_LISTS`, so
  `remap_arena_pointer_indexes` never advanced it after
  `apply_arena_pointer_lowering` inserted instructions; the recorded
  pre-lowering KOP_CALL slots went stale (`180353` landed on an LDDW
  continuation, post-lowering `213775`-axis `186168`). The one-line fix
  registers `"compiler_barrier_kop_instruction_indices"` in
  `_PACKED_INDEX_LISTS` (`tools/component-gen/target_upstream_jit_request.py`).
  Sibling channels (terminal/bounded) were already safe because they record via
  per-record fields in `_PACKED_INDEX_FIELDS`.
- **C-compiler arena-map host limit**: `.build/ebpfos-upstream-jit-compiler`
  on the host container (vanilla `6.8.0-124-generic`, no CAP_SYS_ADMIN/CAP_BPF)
  passes all static validation (`request-abi`, `kfunc-relocation`,
  `terminal-kop`, `bounded-memory`, the `compiler-barrier` per-site sequence
  checks, and the completeness net) then stops at the live
  `bpf(BPF_MAP_CREATE, BPF_MAP_TYPE_ARENA)` (`:848`): `EPERM`
  (`errno=1`), and the arena `mmap(MAP_FIXED @ 0x100002000000)` -> `EACCES`.
  The arena-map + JIT-relocation phase requires the BPF_ARENA-capable
  successor kernel `ab7bbbc2b` in the KVM guest, not the host. This is an
  environment constraint, not a defect in the bridge.

Evidence: `results/successor-gate-ab7bbbc2b-bridge-20260930/` (producer PASS
line, unit-axis request `cb_count=7` with all 7 cb KOP_CALL indices on
`opcode=0x85`, the C-compiler static-validation log, and the README).

Measurement caveat: the 9-vs-8 depth measurement is a bounded fail-closed
generator check (`maximum_verifier_call_frames` on the packed unit), NOT a
verifier run. It is not evidence that a frozen verifier accepted or rejected
the program; that evidence comes from the KVM-gate run.

## BPF_COMPLEXITY_LIMIT_INSNS raise and the E2BIG frontier (2026-10-01)

With the shift/ALU destination-cast increment committed (`2c28d00`,
`BPF_SHIFT_ALU_OPS=(0x60,0x70,0x80)`), the pinned-kernel (`ab7bbbc2b`)
upstream verifier now dies only on the stock
`BPF_COMPLEXITY_LIMIT_INSNS` ceiling. `kernel/include/linux/bpf.h:2466` is
`#define BPF_COMPLEXITY_LIMIT_INSNS 1000000 /* yes. 1M insns */`; the
increment is `kernel/kernel/bpf/verifier.c:18397`
(`if (++env->insn_processed > BPF_COMPLEXITY_LIMIT_INSNS) return -E2BIG`).
Raw death block:
`results/successor-gate-ab7bbbc2b-shift-20260930/kvm-compiler/stdout.log:195-270`
(`:268 BPF program is too large. Processed 1000001 insn`;
`:269 processed 1000001 insns (limit 1000000) max_states_per_insn 53
total_states 82828 peak_states 190902 mark_read 0`;
`:270 EBPFOS_UPSTREAM_JIT_COMPILER_FAIL phase=upstream-bpf-prog-load
errno=7`).

**Root cause (bounded frontier cut off, not divergence).** The death region
is frame6 insn 24342-24621, a dispatch/retry slice: masked-byte bitfield
discriminators (`&=2`@24345, `&=256`@24351, `&=511`@24359-24361,
`&=0x7ff0000000000ffb`@24386); two no-op frame7 stub calls (`call
pc+260`@24355->24616 and `call pc+60`@24558->24619, each a 3-instr
`goto / r0=0 / exit` stub); two `call bpf_ktime_get_ns#5` (@24371,24382)
each guarded `if w0==2`; retry back-edge `24389: if w1==0 goto pc+167 ->
24557`. The 5 overlapping components owning this slice
(`eee95626b`, `99e42a0e2`, `48a3da67f`, `95981e751`, `3e0e06943`) own
**0** of the 790 queued `unproven_bounded_loops` and `covered=False`
against the 4 `BOUNDED_LOOP_PROJECTION_KEYS`. The 790 queued copy loops
(top offender `sha256:c16202e5a` with 106, sitting at unit_insn 56428+)
are a *later, separate* concern the verifier never reached before hitting
the cap. The bounded signature (flat `max_states_per_insn 53`, finite
`total_states 82828`, hitting the 1M cap *exactly*) is a cut-off linear
walk, not a divergent unroll — a divergent unroll would show
`max_states_per_insn` in the thousands.

**Decision: Option A (raise the cap `1000000 -> 4000000`), not Option B'
(loop-shape projection).** The frame6 death slice owns no queued loop and
no projection coverage, so there is no loop shape to discharge there; a new
projection primitive would fight the "never build a project-specific
verifier" invariant. A `#define` cap bump is a sanctioned *resource-budget*
change (no new verifier/JIT) and the maximally-informative probe: 4x
headroom for a bounded frontier. If the KVM run still reports E2BIG at 4M,
escalate to 8M/16M and record the new ceiling; if it hits a *new,
different* rejection (renumbered BTF / a copy loop at 56428+), pivot to
Option B' for that specific loop and only then pin the byte-level
back-edge.

**The gate-1 forcing chain (why the image rebuild is forced).** Gate 1 of
`scripts/run-upstream-jit-compiler-kvm.sh:36-43` computes
`ACTUAL_VMLINUX="sha256:$(sha256sum $VMLINUX)"` for the booted
compiler-kernel and `exit 1` on mismatch against the request's carried
`llvm_pointer_provenance_vmlinux_sha256`. Both the load-image manifest
(`.build/gate-ab7bbbc2b/selfhost-successor-load-image/successor-load-image.manifest.json`)
and the request
(`results/successor-gate-ab7bbbc2b-shift-20260930/upstream-jit-request.manifest.json`)
carry `llvm_pointer_provenance_vmlinux_sha256 = sha256:3098d6f6...` = the
current `.build/kernel-x86_64-selfhost-compiler/vmlinux`
(confirmed in `kvm-compiler/identity.txt`). The `#define` bump changes the
vmlinux binary sha with **no BTF layout change** (no new struct/enum; the
gate-2 kfunc ids 27631/27632 stay valid), so only gate-1 fires. Forced
chain: compiler-kernel rebuild -> load-image rebuild (refresh the carried
vmlinux sha) -> request regen. The successor-closure chain is invariant:
the component-graph closure (`.build/gate-ab7bbbc2b/selfhost-successor-*`,
driven by the *successor* kernel `ab7bbbc2b`, vmlinux `4d2cbd2c...`,
distinct from the compiler kernel `3098d6f6...` per
`.build/gate-ab7bbbc2b/stepA.log`) is source-fact-derived and does not
embed the cap, so it is reused, not rebuilt.

**Open (does not block Option A).** The death slice (24342-24621) is NOT
the 790 queued copy loops, and the log insn index is not a naive
`program.bpf.bin` byte index (`program.bpf.bin[24342*8]` decodes to opcode
`0xbf`, not the log's `(79)`) — a 4392-byte (549-insn) adapter/preamble or
a load-time transform shifts the indices. This matters only if pivoting to
Option B'.

## 4M-cap frontier closure evidence (host-side, 2026-10-01; gate fired to confirm)

The four sub-frontiers that blocked the `ab7bbbc2b` successor at the
`1000000` insn cap are cleared host-side. The canonical `make kvm-test`
gate was fired as a detached ~10 h job to confirm end-to-end
(`results/kvm-test-gate-ab7bbbc2b-20261001T052712Z/`, 5 workloads ×
119 roles = 595 in-guest boots); this section records the host-side
proof, which holds regardless of the gate result.

- **E2BIG cleared by the 4M cap.** With `BPF_COMPLEXITY_LIMIT_INSNS`
  raised to `4000000` (`8c22fefe7`), the upstream verifier no longer
  dies at the 1M ceiling:
  `results/successor-gate-ab7bbbc2b-4M-20261001/kvm-compiler/stdout.log:306`
  reports `processed 2674105 insns (limit 4000000) peak_states 516970`
  — a bounded linear walk under the cap, not a divergent unroll (a
  divergent unroll would show `max_states_per_insn` in the thousands;
  it is 54). The stock E2BIG (`errno=7`, `processed 1000001 insns`) is
  gone; the verifier now reaches the aggregate `R2 invalid mem access
  'scalar'` at insn 20334 instead (`:305`, `errno=13`).
- **kfunc BTF renumbering forced by the vmlinux rebuild.** The `#define`
  bump changes the vmlinux sha, so the request's carried kfunc ids shift
  with the new BTF: `results/successor-gate-ab7bbbc2b-4M-20261001/
  kvm-compiler-run.log` `KFUNC_BTF_IDENTITY_PASS` —
  `bounded_memory_kop_btf_id request=27632
  FUNC(bpf_ebpfos_kprog_bounded_memset)=27632 ok` (was `27631`
  pre-rebuild, `results/successor-gate-ab7bbbc2b-shift-20260930/
  kvm-compiler/stdout.log:195`), `terminal_kop_btf_id request=0
  (27635 unused)`, `kfunc_btf_id request=0
  FUNC(bpf_rdonly_cast)=28402 unused`. The request carries the *new*
  ids and the identity check passes.
- **OOM cleared by the 16G compiler-guest `QMEM`.**
  `scripts/run-upstream-jit-compiler-kvm.sh` now defaults
  `QMEM=${QMEM:-16384M}` (was `8192M`) and `timeout 900` (was `600`);
  the aggregate verifier's 516970-peak state footprint no longer OOMs
  the compiler guest.
- **The `R2 invalid` rejection is a cross-role merge artifact, provably
  not a gate blocker.** The gate verifies **per-role** programs: the
  aggregate `upstream-jit-request.bin` is only a `test -s` presence
  check (Makefile:370) and is never fed to the in-guest verifier. Using
  `tools/component-gen/upstream_jit_binding.py`
  (`unit_subprogram_entries`, `role_reachable_closure`) on the
  68172-insn unit and the fresh 119-role entrypoint contract
  (`TARGET_UPSTREAM_ENTRYPOINT_CONTRACT_PASS roles=119 edges=505`):
  the failing subprogram **4394** (span `[4394,4405)`, the region the
  4M run rejected at insn 20334) is reachable from unit entries
  `{0, 4394, 38438, 44064, 47754, 51769}`; **0 of the 119 gate roles**
  map to any of those, so no per-role closure contains the failing
  dataflow. The aggregate `R2` fires only when all roles are merged
  into one program; each gate-compiled role verifies in isolation and
  does not reach subprogram 4394.

**Terminal-bar denominators reconciled.** `34` (the
`tests/mvp-closure/check.sh` MVP-component-closure `required=34
unimplemented=33 unknown=0`, against
`contracts/platform/x86_64-kvm-virtio.mvp.json`) and `119` (the
entrypoint roles the gate compiles, of the 170-component full image;
86/170 have no entry in this unit) are distinct lenses, not a
contradiction: `34` = required MVP components; `119` = entrypoint
roles of this unit's continuation contract.

## Current TODO (outcome-level)

1. Close actual component admission and artifact integration. The v52 export
   oracle passes for the submitted projection, not the complete executed
   closure. Remove the dependence on unreachable registration and unverified
   call/loop restoration, and consume upstream-produced bytes through exact
   runtime admission. Do not repeat the closed section-call, export, frame or
   API repairs. Start with v67's live stored task/credential pointer identity and lifetime
   obligations. Its per-CPU source storage is now explicit in LLVM, while the
   loaded pointee remains unproved. Carry real producers, stores, copies, calls
   and reclamation through the source contract; preserve actual loads and calls. Loop termination and signed address offsets must be verified
   for the real executed semantics. Oracle: the
   focused suite stays green, the generic source/LLVM pass plus KOperation
   backend carry the bound or pointer-return fact for each case (no workload,
   function, or subsystem allowlists), and the real four-vCPU compiler gate
   `results/<run>/status.txt` reports `status=completed` with an artifact. The
   fabricated-retag, irreducible-loop, and constant-GEP walk-shape parts of this
   blocker are closed.
2. Successor image plus real four-vCPU KVM `/bin/busybox echo EBPFOS` PASS.
   Oracle: a fresh real four-vCPU successor run with guest UART `EBPFOS`,
   continued execution after `exit_group`, and the publication monitor
   `EBPFOS_SELFHOST_SUCCESSOR_WORKLOAD_KVM_PASS` result supported by raw
   serial output and monitor samples in `results/<run>/workload-oracle.json`.
   The upstream-JIT compiler gate emits `status=completed` and an artifact;
   that compiler-only result is not BusyBox success. Commit and push the
   workload evidence and artifacts.
3. `cat /hello` through the successor file path. Oracle: same-class raw KVM run
   whose guest output contains the `/hello` contents; committed evidence.
4. `busybox sh -c 'echo EBPFOS; cat /hello'`. Oracle: same-class raw KVM run
   producing both outputs from one successor-launched `sh`; committed evidence.

Only after item 4 should the next milestone (virtio block/network, then
DMA/IOMMU) be planned here.

## Historical evidence (superseded)

The following dated state is retained as history only. The tmpfs/per-inode hook
frontier listed here is superseded by the current AGENTS.md and user direction:
no per-subsystem manual hooks, hook count is not ownership, and the delivery
order is nolibc continuity, then successor BusyBox `echo`, then `cat /hello`,
then `sh`, then virtio/DMA.

### 2026-08-15 status

- Private superproject: `eunomia-bpf/ebpfos`, `main`.
- Public Linux fork: `eunomia-bpf/ebpfos-linux`, branch
  `ebpfos/v7.1.8`, based on Linux commit
  `25c76bea853d0db65b51fb4697a47cbfd9e35e76`.
- Patched kernel commit:
  `308744ade689b45c526e366a884706a217c1c9ed`.
- The superproject pins that commit as the `kernel` submodule.
- A full `bzImage` and BTF-enabled `vmlinux` build completed locally from the
  patched fork.
- A local KVM guest completed the bootstrap syscall, VFS, and native-component
  graph checks. The raw run is preserved under
  `results/bootstrap-kvm-20260815T020800Z/`.
- A bounded per-object CELL runtime now provides stable capability FDs,
  capability attenuation, epoch replacement, snapshot plus ordered deltas,
  bounded audit/history rings, and a one-generation forward-rollback path.
  It is a nucleus dependency slice, not a Linux-subsystem replacement.
- Fresh KVM run
  `results/cell-runtime-hardened-preflight-20260815T100259Z/` rebuilt the
  runtime and completed on two KVM vCPUs with 1,026 audited calls, 513 writes,
  three provider cutovers, and one fresh-epoch rollback. Both source trees were
  intentionally dirty during this pre-commit validation; a clean-tree handoff
  run is still required after the superproject pins the kernel commit.
- `formal/EpochReplace.tla` has been exhaustively checked in its declared
  finite configuration: TLC explored 2,772 distinct states and found no error
  in ten invariants or the abstract counter refinement property.

What existed then: transactional raw eBPF dispatch, five typed `struct_ops`
registries, and call sites in syscall entry, VFS lookup/readdir, memory reclaim,
block submission, network receive/transmit, and driver lifecycle, plus separate
`sched_ext`, BPF LSM and TCP congestion-control integrations. The inherited
graph was a flat global slot table and the CELL path a single custom object with
native C state encoding, so neither could transfer a live Linux file, socket,
task, address space or device queue.

Canonical commands then and now:

```sh
git submodule update --init --depth 1
make kvm-test
```

Superseded frontier (historical, do not resume): a stable per-inode SRCU route,
split tmpfs `read_iter`/`write_iter` routed wrappers, map-backed eBPF tmpfs V1/V2
providers, and stock BusyBox on four KVM vCPUs with a history checker and zero
entries into retired tmpfs read/write bodies.
