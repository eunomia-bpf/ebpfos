# MC string stores (2026-10-06)

## Result

On the matching 1,006-root BusyBox cut cohort (106,793 native events), the
change moves **790 compiled /22 admitted /21 running to 791 /22 /21**.
`dup_task_struct` moves past codegen; its first stock load failure is now
`calling kernel function kmem_cache_alloc_node_noprof is not allowed`.
There is no admission or composed-running gain.

| Matching run | Compiled | Stock admitted | Bound together | Running | Compiled calls | Fallbacks |
|---|---:|---:|---:|---:|---:|---:|
| R control | 790 | 22 | 22 | 21 | 4,805 | 0 |
| P string stores | 791 | 22 | 22 | 21 | 4,410 | 0 |

Both candidate guests exit 0 without console recovery. The composed guest
passes the workload and matches native BusyBox output. Call-count variation
earns no gain. The stock-only guest loads all 791 objects; the composed guest
substitutes all 22 admitted objects together. All 22 control-admitted objects
are byte-identical. Kernel/verifier: matching Linux 7.1.8, pin `6531fb1b5`,
native variant `/workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/`;
LLVM/Clang 18.1.3. Each guest holds the shared KVM lock, with four vCPUs and
2 GiB. No kernel change, verifier change or budget increase.

Raw: `results/p-string-stores-20261006.tar.gz`, including stock and composed
transcripts, per-root build/load tables, final objects, compiler configuration,
native differential logs, and failed intermediate candidates. Control:
`results/r-unified-6531-20261006.tar.gz`. Large source IR and kernel images
remain in the canonical input location, not results.

## Compiler change

`asm_string_store.h` binds AX/CX/DI and optional SP by LLVM constraints,
expands operands, and uses LLVM's X86 MC assembler parser. REP STOSB/W/L/Q
become an ordinary LLVM store loop; an optional SHR64ri on RCX supplies the
count. Zero count bypasses memory, the index retains all 64 bits, each store
is volatile and aligned to one byte, and output CX/DI/SP follow the native
instruction semantics. Entry uses the native C ABI's clear direction flag.
Direction-changing streams, REPNE, address-size changes and section
directives remain unlifted. Lane U handles the section conventions first.

The pass also removes a closed `read_register("rsp")` / unchanged asm SP
output / `write_register("rsp")` identity. The read must occur immediately
before the asm and have one use; the SP extract must feed only the nearby
write, with no intervening operation except result extracts/debug records.
Live SP values and intervening allocations retain their native operations.
This removes an observed BPF register constraint failure without inventing
a BPF value for native SP. CFG-changing calls are processed from a snapshot
before the existing per-block instruction traversal.

A native differential rejected the first candidate's zero-extension of live
i32 AX inputs to STOSQ: register coalescing can retain nonzero upper RAX bits.
Those inputs now remain opaque. The supported narrow case is constant i32
zero, whose native zero-register materialization clears the upper half on
this LLVM version; the matching native body and constant-zero fixture were
checked. General narrow live inputs are not treated as wider values.

The legacy clear-page exact-text alternative rule remains: alternatives
containing a native CALL are not proven by these STOS differentials. This
step does not claim to have retired every ready exact-text form.

## Verification and attribution

- **90,009 native comparisons:** four STOS widths, masked shift count,
  constant-zero AX, permuted SP outputs, pinned constraints, and the explicit
  named-SP identity pair. Random inputs, unaligned addresses, guard bytes,
  output operands and null-pointer zero counts agree.
- Nine unsupported opcode/constraint fixtures and two open SP identities
  remain unlowered or retain the native named-register operations.
- LLVM verification and seven direct BPF codegen fixtures pass; the MC
  inventory probe regression also passes. The aggregate differential runner
  includes the new test.
- The complete frozen R recipe rebuilds the cohort. After adding the SP
  identity cleanup, all five affected units are rebuilt with the final
  plugin. No previously compiled root is lost.

Five STOSQ sites occur across five units: `dup_task_struct`,
`kernel_init_pages`, and `shmem_get_folio_gfp` retained in the three shmem
roots. The four previously compiled roots still compile; their first
rejections remain respectively pointer bounds, native import permissions,
native import permissions and scalar memory access. Of the 790 existing
objects, 782 are identical. Four other differing objects (`complete_walk`
and three serial8250 roots) contain no new STOS lowering and remain recursive
BPF-call rejects. Their byte variance is recorded, not credited to this
change. All admitted objects are identical.

## Remaining frontier

These are first-failure root counts, not an exhaustive MC opcode inventory;
one root can contain additional forms behind its first failure.

| Opcode or convention | Roots | Status |
|---|---:|---|
| STOSQ with optional SHR64ri | 5 affected units | Lifted; one new compilation |
| CX output constraint | 14 | Remaining copy/string/exception conventions |
| Live native SP output constraint | 8 | Requires meaningful native SP semantics |
| `runtime_shift_*` instruction plus section convention | 4 | U section pass prerequisite |
| Invalid register/token | 28 | Includes caller-held architecture scopes; not a single opcode |
| Bounds or loop load failure | 12 | Unchanged by this landing |

The two observed infinite tree loops require persistent typed writable
pointer authority before their continuations can preserve native writes.
Existing readonly snapshots cannot supply that authority. Some other bounds
failures occur before a loop; splitting the loop cannot repair those accesses.
No fabricated trusted pointer, clamped native input, or fake return is added.
The earlier assigned 109 terminal cases were store/atomic access denials,
not missing exits; see [TERMINAL-ENDPOINTS.md](TERMINAL-ENDPOINTS.md).
