# Relocatable storage uses section offsets

DWFL relocates the sections of an ET_REL input while decoding its DWARF.
The ELF symbol table still records section-relative values. Comparing the
decoded address directly with the symbol value loses an otherwise valid
allocation. A linked executable does not expose this failure because both
addresses are absolute there.

The [renamed-table PoC](../../experiments/v-linking/l9/renamed-tables/analysis.md)
reproduces the missing VAR in the existing pahole static-storage patch. The
component reader's source declaration lookup already identifies the native
symbol, but the module cannot publish it without its actual provider BTF VAR.
The encoder now subtracts the relocated section base for ET_REL before its
existing section, extent and alias checks. Linked-image coordinates stay
absolute. Focused controls retain the alias rejection and compare allocated
machine bytes; real KVM publishes and rolls back the verified table methods.

The failed guest and the failing relocatable metadata control remain raw in
the PoC's results paths. Metadata repair supplies neither storage ownership
nor a verifier permission.

The [real Linux dispatch PoC](../../experiments/v-linking/l9/linux-dispatch/analysis.md)
finds another coordinate mismatch: Native BTF is emitted before final linking
grows earlier allocations in the same output section. The scheduler table's
name and type survive while its section offset changes. Exact-offset lookup
therefore failed before any program-load attempt. The shared resolver now
uses an unambiguous allocated global VAR in its declared section when its
coordinate moved. Same-named local or base-image allocations still require
coordinates. Cold kernel preparation uses the actual unique resident target
as its own anchor, rather than deriving it from an earlier allocation across
that growth. Focused tests retain local-name ambiguity and reproduce an
incorrect earlier-anchor result; the real KVM transaction exercises the
original Source socket and scheduler methods with ext4 peers and rollback.

The [variable linkage-name repair](../../experiments/v-linking/l9/variable-linkage/analysis.md)
finds another identity loss in that same producer: the encoder used a global
variable's C spelling while DWARF already supplied its actual linker name. The
existing linkage patch now retains standard and MIPS variable linkage names,
including a defining DIE followed by a separate specification. External linkage
also distinguishes namespace globals from local storage; lexical depth does
not determine ELF binding. Native layout, allocation and local alias checks
remain separate. A stale explicit name is omitted when only a differently named
symbol remains at the same address. Focused controls preserve allocated bytes,
and the renamed holder publishes verified eBPF in KVM with rollback. No address-
based rename, hand-written BTF declaration or owner adoption repairs the input.

The [static flexible-holder continuation](../../experiments/v-linking/l9/static-flexible/analysis.md)
finds that exact C-size matching in that local lookup discards a named larger
initializer before the complete-allocation check runs. The encoder now retains
only its nominal prefix when the declared linker identity and actual base/section
agree and the whole object fits without overlap. The existing normalizer then
checks the complete allocation and flexible stride. A tail alias can precede its
base and lie beyond the nominal prefix; the local lookup checks that full range
before keeping its name. Stale identities stay absent instead of being inferred
from address/size. Focused unit and static-holder KVM controls pass with unchanged
allocated machine bytes and no owner interface or added call-path instruction.
