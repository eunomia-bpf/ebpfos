# Physical type representatives in compiled-unit joins

LLVM can retain multiple identified types with the same complete physical
shape in an already linked destination module. A later unit can use one source
type for declarations of several distinct global objects. Requiring that
source type to map to exactly one destination type pointer falsely refuses
otherwise compatible declarations.

The compiled-unit linker retains its first type-remapping representative and
accepts another destination representative only after its existing recursive
physical-shape comparison succeeds. Member widths and order, array dimensions,
packing, address spaces and opaque types retain their existing checks. Every
shared symbol is still checked independently. Source/BTF function contracts
remain a separate obligation; this change does not use LLVM physical layout
as a substitute for nominal source contracts.

This changes no global binding: each symbol retains its identity, writable
storage still requires one definition, and repeated constants still require
exact mapped-initializer equality. Equivalent physical shapes can continue
to receive a conservative refusal when their mapped constants differ. The
rule adds no storage, pointer, lifetime or write permission.

The [scheduler replay](../../archive/experiments/sch-file-link/physical-types-20261016/analysis.md)
records the observed false refusal, compiler controls and actual verifier stops.
Joining and emitting a graph establish neither admission nor an entry switch.
