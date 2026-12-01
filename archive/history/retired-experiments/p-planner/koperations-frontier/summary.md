# Transitive compile-in KOperation frontier

Workstream U's same-build snapshot has 60 compiled provider IR units. The generic
`koperation_frontier.py` inventory pass found 11,965 inline-asm/intrinsic
callsites in those units, represented by 979 distinct forms. Of these, 199
forms (10,407 provider callsites) already occur in P's 139-candidate table;
780 forms (1,558 provider callsites) are new. These are unique provider-unit
counts. U's 10,294 reachable callsites across component copies count linked
copies and are not directly comparable. No execution is claimed by this
inventory.

Of the 780 new forms, 727 are numeric annotation `nop` variants (1,173
sites) that the existing metadata lowering recognizes. The remaining 53
forms occur at 385 sites. The largest new machine-operation clusters are
17 per-CPU forms (131 sites, typed-pointer proof needed), one non-atomic
64-bit bit reset (33 sites, descriptor-backed in round 7), six lock mask/other atomic
forms (43 sites; 32/64-bit AND/OR at 23 sites are descriptor-backed in round 8), three hardware-barrier forms (eight
sites, memory-order proof needed), and one 64-bit lock subtraction form
(eight sites, already descriptor-backed). Other forms include alternative
instruction sequences, exception-table user access, and static-key branches;
they retain their exact asm and constraints in `frontier-forms.tsv`.

`merged-asm-table.tsv` preserves the 688 original forms and appends the
780 new forms for the same strict generator and LLVM pass. The committed
`classes.tsv` ranks classes; per-provider inventory logs are under
`results/p-kop-20261001/transitive-frontier-round8/raw/`. Inputs are U's
`results/u-imports-live-providers-20261001/provider-compile.tsv` and P's
`archive/experiments/p-planner/x86-asm-table-round7.tsv`. U's handoff is a current
shared-checkout snapshot, not a committed provider contract yet.

Round 11 adds one 64-bit `tzcnt` form to the ready set. The same form occurs
at 209 sites in 17 transitive provider units; refreshed class and form rows
are in `classes.tsv` and `frontier-forms.tsv`, with raw inventory under
`results/p-kop-20261001/transitive-frontier-round11/`.
