# E: source enclosing objects with retained ABI alignment

Whole original pointer-provenance class: **verified 137 -> 137 / 3471**, trusted
3334 -> 3334, native 0 -> 0. Newly verified: **0**; lost verified: **0**.
This is a useful contract repair with no demonstrated admission gain. It does
not change the passing whole-image share or claim image promotion.

The existing enclosing-object derivation refused every source record carrying
an annotation, including the compiler-retained `bpf:abi-align` layout fact.
This prevented exact original member-to-parent views from reaching the existing
global argument contract. The E route now distinguishes that known layout fact
from other protocols, checks complete Native BTF/source layout and compatible
ABI alignment, and retains the exact member offset. Unknown/conflicting source
alignment, address spaces, Native declaration contracts, qualifiers and layout
mismatches remain excluded from this derivation. A saved original signature is
recovered only when a compiler-inferred argument role hides its member view;
explicit source protocols remain excluded. Default writable-record inference
and closed ordinary-reader routing are unchanged.

This generic source/BTF rule runs on every definition and binding point. It
adds no executable cast, rebasing operation, check or wrapper. The existing
verifier contract still requires the caller's complete allocation, trust,
layout and offset; no source expression supplies those capabilities by itself.
Typed stores, field/write authority, lifetime and tier rules are unchanged.
Rejected functions remain trusted. VERIFY's active reader/import work was
checked before this E repair; provider/callback propagation sites are left to
that workstream. No P repair was taken.

## Controlled replay and validation

Both arms use the original Native49 machine object and the same completed G
kernel from `encoded-source`. The before control is the completed 55-batch
encoded-source replay, whose 3471 objects are exactly the baseline objects in
this compilation receipt. Frozen before/after E SDKs differ only by this
repair. Both process every original module against the same extracted kernel
BTF. Of 3471 modules, 3451 have identical mechanism output and reuse their
baseline object; 20 gain a contract and are repackaged with the frozen census
and BPF code generator. All changed source bodies pass `llvm-diff-18`.
All **3471 BPF executable sections are byte-identical** across arms. This
experiment changes contracts, not ordinary execution.

All 3471 after objects received fresh actual verifier/JIT loads in 55 KVM
batches (64 roots per batch, final batch 15; 2048 MiB per guest). Receipts,
commands, raw loads and exact input paths are retained in
[whole-class-config.json](whole-class-config.json). This is a class admission
replay, not a whole-image execution/composition test or `tools.eval measure`.

The focused host suite passed **2 tests in 145.98 s**, including the enclosing
member offset, unchanged body, child-layout mismatch, incompatible Native
alignment, unknown Native/source contract, explicit source protocol and
compiler-inferred-role cases. The production BTF pass plugin also built.
The real focused two-root load and full-class load agree: clearing an extent
failure does not establish callback-pointer authority. [checks.json](checks.json)
records the commands and retained logs.

The Workspace connection subsequently dropped. The retained preparation and
all 55 replay receipts were already complete. A replacement Workspace Pod on
`will` started at 2026-11-03 21:26:44 UTC; the matching persistent volume and
checkout survived. This workstream performed no restart or runtime configuration
change. Only completed receipts count; no interrupted attempt receives credit.

## Successors and next work

Pointer-provenance first rejections move **2036 -> 2029**, with seven clearing:
three next hit BTF/callback metadata, three memory bounds, and one a Native-call
contract. Two original memory-bounds rejections also clear: one next hits BTF
callback metadata and one has no terminating verifier diagnostic. Memory bounds
therefore move **51 -> 52** overall; offset bounds stay **58 -> 58**.
Other changed roots retain their rejection class, including untrusted/nullable
field pointers and incomplete Native provider contracts.
[changed-modules.csv](changed-modules.csv) gives all 20 exact before/after causes;
[whole-class-transitions.csv](whole-class-transitions.csv) covers all 3471.

This is the first zero-admission repair after the G step's four new admissions,
so the two-consecutive-zero switch condition has not been reached. Next, use
these residual enclosing-object and exact-storage witnesses to select another
G/E repair by likely complete admissions. Check VERIFY ownership before any
P-style propagation work; callback/provider barriers remain visible and owned
elsewhere. The reachability estimate's forbidden shortcuts remain forbidden.

Cleanup reclaimed **32,104,448 allocated bytes** this step from owned superseded
trial outputs after live-owner checks. Current replay inputs, final tests,
raw receipts and other workstreams' files remain. The owned input tree was
10,550,513,664 allocated bytes during the replay, below the 15 GB allowance.
See [cleanup.json](cleanup.json). Prior turns' reclaimed bytes are not counted.
