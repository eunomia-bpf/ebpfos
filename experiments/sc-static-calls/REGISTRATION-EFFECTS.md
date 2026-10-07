# Tracepoint registration source effects

The C++ LLVM pass now retains exact object projections through private actual
arguments and defined returns. Constant descriptor reads use their initializer.
Private stores keep their destination and value paired; mutable storage stays
unresolved. One compiler control previously gave each of two bindings all four
methods. It now gives each binding only its own initializer and stored method,
while still refusing target selection from mutable memory.

Constant event descriptors supply paired tracepoint/probe values through
private helpers. Each binding retains its own method; mutable descriptors
remain dynamic. These controls check compiler discovery and lowering, not
execution of a registration runtime.

Discovery includes `tracepoint_probe_register_prio_may_exist`, which the
canonical `bpf_probe_register` calls. Complete producing flows and private
caller paths are stored once in `registration_effects`; each binding's
registration row references that effect and summarizes its probe candidates.
The saved canonical IR/BTF has **533 contextual register/unregister effects**:
525 have an exact destination, eight remain dynamic. Every effect ledger is
still marked incomplete. Exact destination discovery alone supplies no
registration ownership, inverse-effect execution or publication proof.

Linux raw tracepoint descriptors live inside unions. Typed subobjects now
contribute initializer leaves at their BTF byte offsets; nested stores retain
the containing field's nominal record identity. Constant LLVM GEPs retain
initializers of their exact source storage type when an image VAR record is
unavailable. A compiler control includes a union member, a nested record and
a nested store; all three methods remain dependencies. Indexing union members
does not prove an active member, close alias effects or permit an untyped call.

The missing interface now retains **226 known BPF probes**. Compared with the
previous typed-source graph, subobject and registration discovery adds
**105,904 candidate target edges across 310 tracepoint bindings**, removing
none. All 374 keys, 602 call sites and 104 lexical updates remain; two
unassociated updates still keep binding completeness unresolved. Prototype
compatibility is reported separately for BTF and the LLVM call convention.
An incompatible target is retained as an unresolved dependency and cannot
be selected. The lowering still emits 374 typed entries and replaces 602
trampoline calls without reading their bytes.

Raw compiler evidence: `results/sc-registration-effects-20261007.tar.gz` (members under `sc-registration-effects-20261007/`):
`discovery.json`, `summary.json`, `target-changes.json`, `static-controls.log`,
`indirect-controls.log`, `static-controls/constant_effect_fixture.json`,
`static-controls/mutable_effect_fixture.json`, `static-controls/paired.json`,
`static-controls/subobjects.json` and `static-lower.log`. Earlier intermediate
discovery evidence is preserved in `results/sc-constant-effects-20261007.tar.gz`.
The [compiler representation](../../tools/componentizer/static_calls/README.md)
still requires a compiled runtime for admission, drained publication,
registration rebinding, object/view ownership and rollback.
