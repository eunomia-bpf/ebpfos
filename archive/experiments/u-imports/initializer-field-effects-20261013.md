# Preserve the metadata pointer through its real initializer

**Both allocator blockers still reject.** In one scoped KVM check,
`pcpu_next_md_free_region` rejects nullable `md_blocks` arithmetic at63,
after60 processed instructions. Its real caller `pcpu_chunk_refresh_hint`
rejects its outer restart at40, after53 processed instructions. WK140427
still ranks these at846/845 overlapping BusyBox paths; WK184705 admission
results remain pending. U ran no whole-image batch. Registration stays parked.

The generic compiler analysis now proves that the actual
`pcpu_init_md_blocks` body preserves its parent chunk's `md_blocks` slot.
Before, stores through its loaded array cursor were an unresolved alias.
The analysis forwards the exact source value stored in that cell, then
checks that every write in the entire initializer excludes the cell. The
normal constructor still loses its guarantees at later VM-area and trace
calls. Its final seven field results, and the first constructor's six,
remain unresolved. Effective field reads remain nullable.

## Compiler rule

[`source_call_field_writes.h`](../../../tools/componentizer/idioms/source_call_field_writes.h)
uses MemorySSA to find an exact reaching full-width pointer store before a
direct call. Partial, atomic, volatile and unknown intervening writes refuse.
The source helper may reload that value only after an inductive preservation
check over its complete body, forwarding only this one candidate cell.
Direct cell overwrites and every unresolved write alias reject that check.
Single-object pointer cursors retain their underlying object with an unknown
offset; unknown offsets cannot establish separation within that same object.

Different objects may use an actual caller return's existing `noalias`
contract plus an explicit source NULL check. This is ordinary source address
separation; it grants no verified bounds, pointee type, trust, published field
nullability or modeled lifetime. LLVM defines return `noalias` more strongly
than formal `noalias`; the rule never imports a callee formal's promise into
aliased actual arguments. [LLVM18 language reference](https://releases.llvm.org/18.1.8/docs/LangRef.html#parameter-attributes).
Optimization-only non-null attributes cannot replace the source branch.
Allocation roots re-evaluated in loops refuse, because a saved earlier pointer
is not the new allocation bearing the same SSA name.

Only this C++ analysis header changes in matched before/after field-tool
builds. Source IR, pointer representations, physical interfaces and source
instructions are unchanged. Six selected inputs retain exact writer,
scalar/load authority, source-site, nullability, postcondition and construction
call tables. The improved initializer effect is a separate source fact,
not an effective read contract. All-writer phase, typed pointee and lifetime
checks remain necessary before `md_blocks` can read as non-null.

| Source call | Before: may change pointer slot | After |
|---|---:|---:|
| real `pcpu_init_md_blocks` |1|0|
| real `pcpu_get_vm_areas` |1|1|
| real `__do_trace_percpu_create_chunk` |1|1|
| fixture `initialize_child` |1|0|

## Verification

All176 host controls pass:22 new cell-forwarding cases,36 source-effect cases,
67 actual-constructor-call cases,26 returned-object cases and25 existing
postcondition cases. New cases include an array cursor, overlapping and
partial stores, lifetime ends, unknown calls, volatile/atomic cells, loaded
grandchildren, a store/reload of the parent pointer, poison, re-entered
allocation roots and absence of a source NULL guard. Analysis leaves the
22 input modules byte-identical. Read promotion remains zero.

The representative fixture allocates a separate child, stores it in a
private stack parent, initializes its six words through the loaded pointer,
checks both child guards/data and the untouched NULL pointer slot, then
releases the child. Native Linux uses `calloc/free`; eBPF uses existing stock
`bpf_obj_new_impl/bpf_obj_drop_impl`. Their lifetime contracts are checked by
the existing verifier. This is a private allocation fixture, not execution
of Linux's per-CPU allocator or a proof of its publication protocol.

All2,048 complete outer records match in separate native and eBPF KVM guests,
including selection, result, prefix, marker, NULL pointer and neighboring
words. Both execution observers exit0. The fixture's own source checks every
child word before release. It adds one standard test-only `malloc` allocation
attribute to the real provider; **production type/field annotations added0**,
U production total1. No new KOperation, kernel change, budget or runtime check
is introduced by the compiler rule.

The first BPF fixture requested a target BTF type ID for its program-local
child and resolved to0; the verifier rejected at the existing allocator's
struct-type check. It received no execution or admission credit. The repaired
local-ID fixture passes; its separate native implementation is unchanged and
its original native observations are reused. Failed object/IR and raw log
remain beside `repaired-fixture/`. Table analysis is repeated against the
repaired fixture; both versions retain all unchanged effective tables.

The original allocator pair is checked together with the real helper bodies,
matching load authority and unchanged objects. Both rejected originals remain
unexecuted. Original own-body/BusyBox gains **0**. `pcpu_next_md_free_region`
still needs a checked linked-object array contract; `pcpu_chunk_refresh_hint`
still needs a source restart proof or complete compiled resumption.

LLVM18.1.3/BPFv3, four vCPUs/1GiB per KVM guest. L1 image SHA256
`533673dfcfd0`; separate native image `b068d04e3e74`. Compressed raw commands,
serial logs, failures, source snapshots and final build receipt are in
`results/u-initializer-field-effects-20261013/`. The adjacent [CSV](initializer-field-effects-20261013.csv)
contains2,147 rows/378,368 bytes. Whole-image acceptance remains WK's next run.

```sh
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py controls
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py tables
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py scope
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py native
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py bpf
python3 -I archive/experiments/u-imports/initializer-field-effects-20261013.py analyze
```
