# Private queue construction — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

| Complete original source body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `__init_waitqueue_head` | 1 | 1 | 1 |
| `__init_swait_queue_head` | 1 | 1 | 1 |

Both are singleton source closures in the canonical Linux `2d3e88d9f` /
LLVM18.1.3 input. Their three physical parameters remain unchanged: the
source-layout object, name and lock-class key. The latter two are unused in
this configuration; the fixture passes NULL. Saved matching-image addresses
are `ffffffff812a5820` and `ffffffff812a5840`, respectively. Neither function
occurs in the historical 1,012-function BusyBox trace. This is configured-image
closure credit, not additional measured BusyBox execution.

The [written design](../../archive/history/2026-10-10-kernel-writes-before-typed-control.md#private-self-pointer-construction-pilot-design)
preceded the pilot. The C++ LLVM/libbpf analysis retains each original
four-byte lock initialization and both volatile eight-byte self-pointer
stores. It records six source writes: two complete numeric-union zero
representations and four bounded subobject borrows from argument 0, offset 8.
The exact BTF destination pointee is `list_head`; no integer address is
recovered, pointer cast authority added or runtime object imported.

The initial stock load rejected the pointer spill from a constructor into its
caller's stack frame. The generic C++ placement pass now uses LLVM's ordinary
IR inliner for a nonrecursive private constructor when its source and
destination borrow derive from the same argument and the actual caller owns
stack storage. LLVM inlining legality is checked. The component linker's
`noinline` staging hint does not prevent this placement; treating it as a
safety restriction reproduced the same rejection, also retained in the raw
evidence. Complete source bodies and their memory operations remain compiled.
The original function/field declaration is retained on the cloned writes.
No verifier or limit changes, bytecode repair or native helper is involved.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-queue-init-closures-20261007.tar.gz (record)](../../archive/history/data/u-queue-init-closures-20261007.tar.gz.md), `results/u-queue-init-closures-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-u-imports-rounds.md#queue-init-closures).
