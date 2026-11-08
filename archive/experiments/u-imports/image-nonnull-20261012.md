# Checked non-null arguments across the image

The compiler now computes argument nullability before per-function extraction
and transports grounded non-null facts into the existing global-call BTF
contracts. The kernel accepts `arg:untrusted` with `arg:nonnull` only after
checking the actual caller's pointer, nullability, address space and native
pointee. This preserves read-only probe accesses and grants no trust, lifetime,
field write permission or verifier budget. The kernel change is `c51102437`;
the [compiler analysis](../../../tools/componentizer/idioms/image_nonnull_arguments.h),
[contract emitter](../../../tools/componentizer/idioms/image_nonnull_contracts.h),
[assembly caller analysis](../../../tools/componentizer/idioms/image_nonnull_assembly.h)
and [CSV](image-nonnull-20261012.csv) describe this step.

The inference starts with actual object addresses and checked source argument
contracts, then reaches a least fixed point across every closed direct caller.
An explicit source NULL edge can supply a nullability obligation for a pointer
load or ordinary pointer-returning call; L1 must still prove that the actual
value is a pointer of the required kind. LLVM's optimizer-only `nonnull` and
dereferenceability attributes, callee dereferences, integer addresses, poison,
unresolved indirect calls and circular caller assertions are not seeds.
Rerunning removes stale inferred parameter attributes. Source instructions,
NULL branches, physical arguments and source debug types remain unchanged.
The parameter attribute is not LLVM's `nonnull` attribute. Existing size,
read-only and address contracts remain attached to their original parameter.

Actual assembler calls and address references are included structurally using
LLVM MC, including module data, assignments and symbol arithmetic. A named
assembler use prevents ordinary LLVM callers alone from closing that target.
Unresolved physical transfers leave exported interfaces open. This fixes the
counterexamples of `call sink` and `.quad sink`, which have no LLVM operand use
of `sink`. Private aliases and LTO source identities retain the same obligation.
The canonical linked IR is read in place, never copied, and this is an argument
analysis, not a whole-image compilation or admission run. Earlier source-only
counts of 1,381 and 1,557 candidates are diagnostic; the final assembly-aware
analysis reports **813** candidates among **29,820** pointer formals in eleven
rounds. It processes 537 distinct assembler templates, 11,206 symbol references,
one unresolved transfer and eight executable raw-byte templates. All exported
interfaces remain open on that source input. Prepared-image counts remain WK's
job. **47 argument controls, 29 assembler controls and 13 contract controls**
pass; the actual preparation executable and type plugin build successfully.

The priority hubs still have real missing proofs. `_prb_read_valid`'s sequence
output has grounded callers, but its ring input and optional outputs do not.
Its descriptor/info loads have no source NULL check, and constructor aliases,
allocation identity, later writers and publication remain unresolved.
`__mod_zone_page_state` and `_copy_from_user` have open physical call interfaces;
neither gains a fabricated non-null input. Field construction, linked and
deleted states still need the all-writer proof. No field reload is promoted.
Original admission gains **0**; WK containing measurement remains pending.
Annotations **0 added / 1 U total**.

Thirty-one load-only controls pass on a real four-CPU KVM guest. Ordinary task
and stack pointers pass. A source NULL check on a task field passes; the same
unchecked field rejects. NULL, nonzero scalars, wrong pointees, interior typed
pointers, user/per-CPU space mismatches, writes through the read-only input and
unchecked nullable reloads reject. The old untrusted-only NULL/scalar interfaces
keep their previous behavior. The stock callback rule rejects a global callback;
freplace explicitly refuses the new unchecked precondition.

A real counterexample prevents using absence of `PTR_MAYBE_NULL` as sufficient
evidence on probe-only inputs: `bpf_rdonly_cast(NULL, type)` and old untrusted
global arguments can have that abstract shape. New non-null callers therefore
refuse probe-only provenance, including NULL/scalar forwarding through an old
global. A new non-null declaration does not grant those inputs trust. Forwarding
an independently verified untrusted input remains conservatively unsupported.
The runtime nullability mask now records the old untrusted NULL permission.

The generated C reader uses the inferred contract on one independently checked
global, called with the original mapped storage address. All **2,048 records**
match the same C source on separate native Linux, including zero, all-one and
wrapping words. The test validates source observations and the checked argument
interface; it does not execute any original hub or prove publication/lifetime.
[Source and execution orchestration](image-nonnull-20261012.py).

Actual final candidate image SHA-256:
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
candidate vmlinux:
`78e3ae73e635875fb05740638c742a99926146b76f4e6425d21fc6b2c9c5302d`;
separate native image:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The fixture-free candidate builds pinned kernel `fd131b2a4` with exactly the
three committed contract changes, canonical configuration, LLVM 18 and the
global-function pahole. It is available to WK at
`.build/u-image-nonnull/image/`; WK adoption is not assumed.

Raw: `results/u-image-nonnull-20261012/`, compressed compiler/source reports,
kernel build commands, actual-image identities, native and candidate serial
logs and output archives. Initial diagnostics are retained: the obsolete
`reg->off` spelling (this kernel tracks pointer
offsets in `var_off`); an absent sysfs mount; and controls that expected guarded
native fields to stay untrusted or reached callback/freplace checks with the
wrong program setup. The final matrix uses a real typed field guard, the stock
callback diagnostic and an EXT program with valid flags. No failed check is
counted as a passing contract check. Native execution is reused unchanged after
the candidate-only repair; final candidate observations still match exactly.

[Containing WK check `2c5dca0c4b13`](../../history/wk-runs/wk-hubs-20261012T151902434017Z.md)
contains compiler commit `d78022c12` and reports selected-hub **+0/+0/+0** with
unchanged zone/ring refusals. It still uses image `5685a9928bbe`, which lacks the
new untrusted/non-null argument contract. It therefore supplies containing
compiler feedback, not acceptance of kernel `c51102437` or its candidate image.
The copy hub has an earlier runtime-constant binding stop, owned by P; nofault
retains `no_diagnostic`, owned by V. No admission gain or isolated attribution
is claimed. Construction-call commit `30b892cc6` is later than this measurement.
