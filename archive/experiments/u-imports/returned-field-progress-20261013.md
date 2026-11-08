# Returned objects: retain construction failures and summarize object-return paths

The generic source compiler can now summarize a pointer field on the paths
that return its exact constructor object. This is a step toward the allocator's
field guarantee, with **zero admission gains**. `_find_next_bit` and its real
caller remain admitted. `pcpu_next_md_free_region` still stops on nullable
`pcpu_chunk.md_blocks` arithmetic; its real `pcpu_chunk_refresh_hint` caller
still stops on the outer metadata-dependent restart loop.

The preceding [writer recovery](allocator-writer-layout-20261013.md) identifies
the original returned record without granting allocation facts. The new code
extends the existing normal-return field analysis in
`tools/componentizer/idioms/pointer_field_postconditions.h` and its existing
`--postconditions` output in `field_write_table.cpp`. It changes no source IR,
BTF, runtime, kernel, budget or KOperation. Manual annotations added **0**, total
**1**; generated argument requirements added **0**. WK's containing run is
pending; no new BusyBox or closure credit follows.

## Source rule and its limits

The existing exact-value analysis remains responsible for stores, joins,
aliasing, partial writes, atomic operations, opaque calls and re-entered SSA
definitions. The returned-object query selects only direct returns of the
same source root and final PHI edges that select that root or literal NULL.
NULL failure returns supply no object's field guarantee. The final return
block's writes and calls are still applied to every selected incoming state.
All selected paths must establish the same field value. Source NULL evidence
is checked at each selected edge, rather than lost at a merged root/NULL return.

The root is identified by the existing original DWARF/native-BTF record and
single source call-result check. It may itself be nullable: selecting its
identity does not prove allocation, freshness, bounds, non-aliasing, lifetime,
publication or concurrent stability. Unhandled selects, nested return PHIs,
offsets and mixed roots supply no returned-object result. The existing
all-normal-return query for formals and globals retains its behavior.

In the existing TSV schema, `object=returned_object` identifies this conditional
query. `normal_returns` counts selected source return edges (or direct returns)
for that query; for formals/globals it counts normal return statements.
`read_promotion` remains **0** in every row. An exact value or nonzero address
is one construction obligation, not a usable pointer or a published field fact.

`pcpu_create_chunk` now has seven field results, each covering two object-return
edges; `pcpu_alloc_first_chunk` has six, each covering one direct object return.
All thirteen results remain **unresolved**. In particular, `md_blocks` is stored
before the source allocation-result check, then calls can overwrite the slot.
The analysis retains those calls as possible writes. Their effects, object and
pointee lifetimes, later writers and publication must be proved before a reader
can obtain a stronger field contract. The earlier 28/29 unresolved writer/alias
counts and nullable field tables are unchanged. A blanket non-null field would
incorrectly reject legitimate NULL construction stores.

## Checks

One four-object KVM group checks both original roots and their real callers
with unchanged executable objects and newly generated authority tables:

| Source function | Result | Processed instructions | Current stop |
| --- | --- | ---: | --- |
| `_find_next_bit` | admit | 430 | No own-body stop; WK closure pending |
| `find_next_clump8` | admit | 433 | No own-body stop; WK closure pending |
| `pcpu_next_md_free_region` | reject | 60 | Arithmetic on `untrusted_ptr_or_null_` loaded from `md_blocks` |
| `pcpu_chunk_refresh_hint` | reject | 53 | `infinite loop detected` on the outer restart |

The allocator's inner signed-index scan was already lowered with its source
bound and saved progress. Its caller's outer advance depends on metadata values;
the constructor summary supplies neither their range nor a restart bound.
The rejected objects are not executed. No further rejection after these stops
is claimed to have been measured.

The selected compiler comparison covers the two constructor originals, the
private constructor fixture and those four original core/caller modules.
All seven source modules and their scalar, load/authority, writer-site, pointer-
writer and effective-nullability outputs are unchanged. Only the optional
returned-object summary gains rows. The private fixture's field result is
literal NULL on its single object-return path, with zero read promotion.

Twenty-six new C++ controls cover successful and NULL-failure returns, source
checks, multiple selected edges, different field values, writes/calls after the
return merge, partial/atomic/alias writes, readonly and opaque calls, loops,
re-entered values, integer addresses, unreachable returns and unsupported return
forms. Optimization-only LLVM `nonnull` does not supply a checked fact.
All pass. The existing 25 field-postcondition controls, ten returned-layout
writer controls and 55 call-instantiation controls also pass. The initial test observer called the source proof
with a null analysis result and asserted; guarding the observer's optional
result fixes that host test, without a product change.

Two separate four-vCPU/1-GiB KVM guests repeat the existing complete constructor
fixture: original code on separate native Linux and compiled code on L1.
All **2,048** records match: input, result and prefix, NULL pointer field,
marker and neighboring words. This fixture exercises successful object returns
and NULL exits using private global storage. It does not execute Linux's chunk
constructors, establish live allocation/lifetime or demonstrate a non-null
published field. The executables are unchanged from the preceding writer test;
the analysis itself does not rewrite code.

LLVM/Clang 18.1.3; L1 image SHA256 `533673dfcfd0`, separate native image
`b068d04e3e74`. The scoped objects and fixture were produced by the frozen
compiler recipes in the preceding reports. Current C++ field analyzer, inputs,
full tables, test sources/logs, image/tool identities and command receipts are
retained compressed under `results/u-returned-field-progress-20261013/`.
No canonical IR, BTF or image was copied. [CSV](returned-field-progress-20261013.csv)
contains 2,095 rows and 365,007 bytes, including the 2,048 complete pairs.

Replay orchestration:

```sh
python3 archive/experiments/u-imports/returned-field-progress-20261013.py prepare
python3 archive/experiments/u-imports/returned-field-progress-20261013.py scope
python3 archive/experiments/u-imports/returned-field-progress-20261013.py native
python3 archive/experiments/u-imports/returned-field-progress-20261013.py bpf
python3 archive/experiments/u-imports/returned-field-progress-20261013.py analyze
```

Restore the small derived inputs and frozen executables from the compressed
archive before replay; use a fresh raw directory for new observations.
