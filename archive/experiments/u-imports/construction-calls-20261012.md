# Constructor fields with actual caller storage

The field table can now instantiate a constructor's normal-return pointer
values with actual call operands. Caller BasicAA distinguishes fixed stack and
defined static objects when the callee formals alone may alias. This supplies
construction evidence; it establishes no linked/deleted phase or reader fact.
[C++ rule](../../../tools/componentizer/idioms/image_field_construction.h),
[table interface](../../../tools/componentizer/idioms/field-write-table.md),
[CSV](construction-calls-20261012.csv).

`--construction-calls FILE` retains callee/caller/location, source and canonical
field identities, actual storage, reachable normal returns and value class.
A distinct object clears a clobber only after the entire constant write span
is checked inside that actual object; unknown/crossing/overflowing spans remain
possible clobbers. Root identity alone was an overreach in the initial diagnostic
and has been repaired before acceptance. Direct calling conventions must match.
Exact overlapping pointer writes replace the value; partial/integer writes,
unknown aliases, conditional atomics, opaque calls and assembly invalidate it.
Branches and loops reach a finite fixed point without caps. Undefined/poison
values, weak/external objects, variable allocations, invalid offsets and opaque
allocation/loaded roots remain unresolved. The result assumes exclusive
sequential access; escape, all later writers, pointee, lifetime and publication
remain obligations. NULL and integer representations retain their classes.
Every `read_promotion` is 0. Input IR and default permissions stay unchanged.

The real linked `setup_log_buf` → `prb_init` call produces three exact rows at
offsets **8/16/56**. Its object is known, but later writes through descriptor,
info and data operands still lack a proof of distinct allocation identity.
All three return values remain unresolved. Source allocation NULL tests do not
establish a live published ring field. `_prb_read_valid`'s nullable reload remains
refused. Original gains **0**, annotations **0 added / 1 U total**; WK acceptance
pending.

**55 helper controls** pass with byte-identical input IR. **Eight product cases /
sixteen rows** distinguish disjoint/overlapping stack/static roots, NULL, integer,
loaded and opaque operands. The option works without `--postconditions` and
repeats exactly. **25 existing constructor controls** and **31 field controls**
pass. Ordinary scalar/write/pointer/nullability/postcondition outputs remain
byte-identical; four default outputs also match the prior published U executable.

Fresh four-CPU KVM guests execute the private C constructor on candidate image
`537ff7025036` and separate native image `b068d04e3e74`. All **2,048 records**
match, preserving five input words and both neighboring markers. Pointer slots
are observed as private representation words and never dereferenced. The new
call rows correctly classify the actual copied word as an integer address and
the cleared slot as NULL. This is sequential source evidence, not kernel
pointee validity, opaque allocation alias exclusion, concurrency or hub execution.
The unchanged source/binaries come from
[the preceding constructor comparison](constructor-postconditions-20261012.md);
both guests and the actual-call table are new.

Raw: `results/u-image-nonnull-20261012/construction-*`, compressed source hashes,
build/test commands, product/core rows and fresh serial/output archives. The
first build's missing libbpf include is retained separately. Guest commands
record exact image identities; the CSV extracts counts and verdicts.
