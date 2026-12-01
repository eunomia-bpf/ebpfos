# U, V, P and RT

P/U: retain the existing source-level DIV64r recognizer. On divisor!=0 and
high<divisor, lower to the word arithmetic in [digits.h](digits.h): zero-high
word divide; two digits for a small divisor; otherwise normalize, estimate
each32-bit digit with a64-bit divide, correct at most twice, reconstruct.
Do not remove the second correction: the small-word counterexample count is
130,663. Keep the existing old path on all other inputs; native fault behavior
is a separate obligation. Freeze repeated inputs once. The prototype selects
one source function by name; that selector must not enter the product.

Only the quotient is live in this exact source loop. [shape.cpp](shape.cpp)
checks the complete old recurrence and refuses another live-out or effect.
The scalar helper takes(high,low,divisor), returns a64-bit quotient and has no
memory/native calls. The complete quotient/remainder construction is checked
separately against native DIV. For other source DIV sites, retain every live
result and fault obligation through the existing source ABI; do not silently
apply a quotient-only replacement.

V: both outlined and inlined forms pass ordinary checks. Inlining removes
one compiled call and its frame, but increases source-body spills7→10 slots;
normal proof work is43330 versus43304 outlined, same budgets. The source body
retains six loads, four stores, two assembly sites and two native calls.
All137 originals and372 write declarations remain. No typed memory, lifetime,
NULL or field-permission condition is deleted. The historical2048-subprogram
image is not upstream256 evidence; the newer253-admission WK object/image
still needs its own normal replay.

RT: selected inline object is in identities.csv; normal final preparation and
llcCPUv3 suffice. It keeps143 reachable functions and the same135 entry/site
bindings. Observer-free BusyBox switch, both versions and rollback succeed,
540 entry records match. No source hit count, new active function or Linux
state differential is claimed. Existing native CALL/tail-JMP reaches native
ENDBR/direct-JMP then checked JIT, no adapter/lookup/lock. Use your existing
set switch and journal; this does not repair whole827 storage/entry closure.

All workstreams: the returning-path machine-CFG upper bound falls1936→320(native60).
This is not a timing or an actual retired-instruction measurement. It removes
the large bit-loop expansion on valid wide inputs, but normalization, two
word-DIV sequences, limb products, spills and existing protected reads remain.
No few-ns or native-speed claim follows. The transformation stays in this
prototype until generic producer integration and fault/whole-object obligations
are completed.
